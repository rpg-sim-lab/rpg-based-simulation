---
status: active
layer: frontend
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-MAP-FOLLOWS-ONE-BODY-THROUGH-A-DAY
phase: open
date: 2026-12-24
tags: []
---

# TCK-20261224-THE-MAP-FOLLOWS-ONE-BODY-THROUGH-A-DAY

## Title
The map follows one selected body and draws its trail for the day

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 5; src 0; layers 1

## Request Summary
Hold (#1093 8028516695): frontend work slows until rendering is decided. This ticket is on hold completely.

Update 2027-01-02: the rendering direction is decided: a Godot viewer (rpg-private#2 8299664388, docs/viewer/viewer_wiring_plan.md). Following a body and its trail become part of the viewer's map. Do not build this on the web map; it stays on hold until the owner says what becomes of the web map (wiring plan, section 7).

Child 4 of TCK-20261224-EPIC-WATCHING-THE-WORLD-LIVE-MAP-BODY-INSPECTOR-AND-CHRONICLE. Sites were read on main 99249d9f9 by a survey (inspected, nothing run). Confirm each against a live server first.

## Scope
1. A follow switch keeps the selected body in view as it moves; dragging the map turns it off.
2. A trail of the selected body's positions for the current day, bounded, drawn on the existing canvas.
3. When the body dies, following stops and the panel says so, with a link to its chronicle row.

## Out of Scope
- Any change to goal scoring, strategy, cognition, tactical or self-model code, or to the simulation. This is read models and frontend only.
- The Godot viewer, a new page layout or the HUD design system (parked HUD plan).
- Trails for bodies that are not selected.

## Acceptance Criteria
1. Frontend tests: follow keeps the body in view, a drag stops it, the trail is bounded, and a death ends it.
2. The epic's scene is watched once on a running server and described in the PR body: world, body, what was seen.
3. CI green; one independent review.

## Related Tickets
- TCK-20261224-EPIC-WATCHING-THE-WORLD-LIVE-MAP-BODY-INSPECTOR-AND-CHRONICLE
- TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD
- TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES
- TCK-20260822-DURABLE-SELECTION-STATE (parked HUD ticket; same files)

## Related Docs
- docs/plans/systemic_world/roadmap.md (section 12.6, P0)
- docs/core/state.md

## Related Stored Artifacts
None.

## Related Code Areas
frontend/src/components/GameCanvas.tsx, frontend/src/hooks/useCanvas.ts

## Assumptions / Open Questions
- The trail is built in the browser from the live messages. It starts when the body is selected.

## Durable state, lifecycle and clocks
None on the server.

## Problem
A reviewer loses a body as soon as it leaves the screen.

## Approach
Camera follow and a client-side trail.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
