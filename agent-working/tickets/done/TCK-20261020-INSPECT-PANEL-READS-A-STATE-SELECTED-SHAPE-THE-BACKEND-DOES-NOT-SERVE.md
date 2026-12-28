---
status: historical
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20261020-INSPECT-PANEL-READS-A-STATE-SELECTED-SHAPE-THE-BACKEND-DOES-NOT-SERVE
phase: done
date: 2026-10-20
tags: []
---

# TCK-20261020-INSPECT-PANEL-READS-A-STATE-SELECTED-SHAPE-THE-BACKEND-DOES-NOT-SERVE

## Title
The frontend InspectPanel reads selected_entity from /state?selected=, a legacy V1 shape the backend no longer serves; move it to the entity detail and quest history endpoints

## Status
DONE

## Disposition
SUPERSEDED

## Disposition Rationale
Superseded by TCK-20261224-THE-INSPECTOR-AND-CHRONICLE-PANELS-WAIT-FOR-THE-RENDERING-DECISION, which is open and on hold. It carries the move of the panel to `GET /api/v1/entities/{id}` and the frontend test of the panel's data source.

From `agent-working/tickets/todos/watching-the-world/TCK-20261224-THE-INSPECTOR-AND-CHRONICLE-PANELS-WAIT-FOR-THE-RENDERING-DECISION.md` at origin/main (b8ad79791):

```
Hold (#1093 8028516695): frontend work slows until rendering is decided. The owner slowed frontend work until rendering is decided; this ticket holds the panel parts of TCK-20261224-THE-BODY-INSPECTOR-SHOWS-WHY-A-BODY-ACTS-AND-WHAT-IT-BELIEVES and TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES, so each of those can close on its server side. Child 5 of TCK-20261224-EPIC-WATCHING-THE-WORLD-LIVE-MAP-BODY-INSPECTOR-AND-CHRONICLE. Closes TCK-20261020-INSPECT-PANEL-READS-A-STATE-SELECTED-SHAPE-THE-BACKEND-DOES-NOT-SERVE (same panel and hook) when it lands.
1. The panel reads `GET /api/v1/entities/{id}` instead of `/state?selected=`, which the server never answers (`frontend/src/hooks/useSimulation.ts:281-286`).
4. Frontend test pins the panel's data source.
```

That text does not name this ticket's quest history move (`GET /api/v1/entities/{id}/quests`, paged) or the check against a live server. The change that closes this ticket adds both to it, under a heading naming this ticket, in its Scope and Acceptance Criteria.

Never done: the panel change and its test. `useSimulation` still polls `/state?selected=` on origin/main.

Owner approval to close: #1093 8067514804 (2026-12-25).

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
While building TCK-20261020-ENTITY-LIST-RETURNS-A-BOUNDED-SUMMARY-NOT-THE-FULL-DETAIL (branch rpg-entity-list-summary), Lane B found that `frontend/src/components/InspectPanel.tsx` (the Quests tab) reads `selected_entity` from `/state?selected=`, a legacy V1 shape the current backend does not serve. Nothing in the frontend calls `/api/v1/entities`. So the inspect panel's entity detail is probably empty or stale in the live dashboard.

## Scope
- Confirm what the panel shows today against a live server.
- Move the panel to `GET /api/v1/entities/{id}` (detail) and `GET /api/v1/entities/{id}/quests` (paged history), once that PR lands.
- Add a frontend test that pins the panel's data source.

## Out of Scope
- Backend read-model changes (the entity-list ticket).

## Acceptance Criteria
- The Inspect panel shows live entity detail and quest history from the v1 API, with a test.

## Related Tickets
- TCK-20261224-THE-BODY-INSPECTOR-SHOWS-WHY-A-BODY-ACTS-AND-WHAT-IT-BELIEVES (2026-12-24, rpg-planner: this ticket is done and closed inside that one)
- TCK-20261020-ENTITY-LIST-RETURNS-A-BOUNDED-SUMMARY-NOT-THE-FULL-DETAIL

## Related Docs
- the read_model_service_contract.md

## Related Stored Artifacts
- none

## Related Code Areas
- frontend/src/components/InspectPanel.tsx
- src/api/routes/entities.py

## Assumptions / Open Questions
- Is the panel already broken in the live dashboard, or does some other path feed it?

## Implementation Notes
After the entity-list PR merges.

## Test Summary

## Files Changed
none (closed with no implementation).

## Completion Summary
Closed with no implementation (SUPERSEDED), 2026-12-25; see Disposition Rationale.
