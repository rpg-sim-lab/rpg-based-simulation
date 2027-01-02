---
status: active
layer: frontend
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-INSPECTOR-AND-CHRONICLE-PANELS-WAIT-FOR-THE-RENDERING-DECISION
phase: open
date: 2026-12-24
tags: []
---

# TCK-20261224-THE-INSPECTOR-AND-CHRONICLE-PANELS-WAIT-FOR-THE-RENDERING-DECISION

## Title
The inspector and chronicle panels wait for the rendering decision

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 4; src 1-150; layers 1

## Request Summary
Hold (#1093 8028516695): frontend work slows until rendering is decided. The owner slowed frontend work until rendering is decided; this ticket holds the panel parts of TCK-20261224-THE-BODY-INSPECTOR-SHOWS-WHY-A-BODY-ACTS-AND-WHAT-IT-BELIEVES and TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES, so each of those can close on its server side. Child 5 of TCK-20261224-EPIC-WATCHING-THE-WORLD-LIVE-MAP-BODY-INSPECTOR-AND-CHRONICLE. Closes TCK-20261020-INSPECT-PANEL-READS-A-STATE-SELECTED-SHAPE-THE-BACKEND-DOES-NOT-SERVE (same panel and hook) when it lands.

Update 2027-01-02: the rendering direction is decided: a Godot viewer (rpg-private#2 8299664388, docs/viewer/viewer_wiring_plan.md). The panels become part of the viewer's HUD. Do not build them on the web page; the hold stays until the owner says what becomes of the web panels (wiring plan, section 7).

## Scope
From TCK-20261224-THE-BODY-INSPECTOR-SHOWS-WHY-A-BODY-ACTS-AND-WHAT-IT-BELIEVES:
1. The panel reads `GET /api/v1/entities/{id}` instead of `/state?selected=`, which the server never answers (`frontend/src/hooks/useSimulation.ts:281-286`).
From TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES:
3. A panel in the existing sidebar. A row names the body and the tick, and a click selects the body.
From TCK-20261020-INSPECT-PANEL-READS-A-STATE-SELECTED-SHAPE-THE-BACKEND-DOES-NOT-SERVE:
- Confirm what the panel shows today against a live server.
- Move the panel to `GET /api/v1/entities/{id}` (detail) and `GET /api/v1/entities/{id}/quests` (paged history), once that PR lands.
Checked (death count): the page already shows `stats.total_deaths` from `GET /api/v1/stats`; the server's total is wrong (it counts only ids that leave state.entities, and dead bodies stay), so the fix is server work, in TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES Scope 5. Nothing is left here for it.

## Out of Scope
- Any change to goal scoring, strategy, cognition, tactical or self-model code, or to the simulation. This is read models and frontend only.
- The server side of the inspector and the chronicle (their own tickets).
- The Godot viewer, a new page layout or the HUD design system.

## Acceptance Criteria
From TCK-20261224-THE-BODY-INSPECTOR-SHOWS-WHY-A-BODY-ACTS-AND-WHAT-IT-BELIEVES:
4. Frontend test pins the panel's data source.
From TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES:
4. Frontend test: rows show, and a click selects the body.
From TCK-20261020-INSPECT-PANEL-READS-A-STATE-SELECTED-SHAPE-THE-BACKEND-DOES-NOT-SERVE:
- The Inspect panel shows live entity detail and quest history from the v1 API, with a test.
- CI green; one independent review.

## Related Tickets
- TCK-20261224-EPIC-WATCHING-THE-WORLD-LIVE-MAP-BODY-INSPECTOR-AND-CHRONICLE
- TCK-20261224-THE-BODY-INSPECTOR-SHOWS-WHY-A-BODY-ACTS-AND-WHAT-IT-BELIEVES
- TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES
- TCK-20261020-INSPECT-PANEL-READS-A-STATE-SELECTED-SHAPE-THE-BACKEND-DOES-NOT-SERVE

## Related Docs
- docs/engine/contracts/frontend.md

## Related Stored Artifacts
None.

## Related Code Areas
- frontend/src/hooks/useSimulation.ts
- frontend/src/components/

## Assumptions / Open Questions
- The rendering decision (#1093 8028516695) is taken; still open is whether these web panels are dropped (proposal) or built.

## Durable state, lifecycle and clocks
None: read models and frontend only.

## Problem
The inspector panel reads a shape the server never sends, and there is no chronicle panel.

## Approach
Only if the owner wants them on the web page: wire the panels to the server routes of the two source tickets.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
