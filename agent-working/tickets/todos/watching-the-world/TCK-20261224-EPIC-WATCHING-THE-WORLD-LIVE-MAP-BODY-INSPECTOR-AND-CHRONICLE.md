---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261224-EPIC-WATCHING-THE-WORLD-LIVE-MAP-BODY-INSPECTOR-AND-CHRONICLE
phase: open
date: 2026-12-24
tags: []
---

# TCK-20261224-EPIC-WATCHING-THE-WORLD-LIVE-MAP-BODY-INSPECTOR-AND-CHRONICLE

## Title
P0: watch the world through the live map, a body inspector and a day chronicle

## Status
EPIC_SCOPED

## Tier
epic

## Type
feature

## Priority
P1

## Request Summary
Update 2027-01-02: the rendering direction is decided: a Godot viewer (rpg-private#2 8299664388, docs/viewer/viewer_wiring_plan.md). Children 4 and 5 are not built on the web page; what they ask for moves into the viewer, and whether the two tickets then close is an open question to the owner (wiring plan, section 7). The server side of child 2 goes on as it is.

Hold until then (#1093 8028516695): frontend work slows until rendering is decided. Children 2 and 3 go on server side only; their panels wait in TCK-20261224-THE-INSPECTOR-AND-CHRONICLE-PANELS-WAIT-FOR-THE-RENDERING-DECISION; child 4 is on hold.

Roadmap section 12.6, piece P0. The scene: a reviewer follows one body for a day. The map shows it move, the inspector shows why it acts, and the chronicle lists the day's deaths, kills, births and trades with causes. No logs are read.

P0 was to start after the milestone 1 record. The owner let it start now (#1093 8024823309, which names it).

## Scope
1. TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD
2. TCK-20261224-THE-BODY-INSPECTOR-SHOWS-WHY-A-BODY-ACTS-AND-WHAT-IT-BELIEVES (server side)
3. TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES
4. TCK-20261224-THE-MAP-FOLLOWS-ONE-BODY-THROUGH-A-DAY (on hold, #1093 8028516695)
5. TCK-20261224-THE-INSPECTOR-AND-CHRONICLE-PANELS-WAIT-FOR-THE-RENDERING-DECISION (held, #1093 8028516695; closes TCK-20261020-INSPECT-PANEL-READS-A-STATE-SELECTED-SHAPE-THE-BACKEND-DOES-NOT-SERVE). The direction is decided (2027-01-02, Godot), so the web panels are not built; this epic cannot close before child 5 is done or closed by the owner.

Order: 1 first. Then 2 and 3, which may run side by side. 4 last.

Added 2026-12-24 by owner decision (#1093 8028699356): the run review tool. It is built before the PixiJS comparison and the player panels, and it is the one exception to the frontend slowdown (#1093 8028516695).
5. TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE
6. TCK-20261224-A-REVIEW-PAGE-PLAYS-BACK-A-COMPLETED-RUN-FOR-THE-WORLD-OR-ONE-BODY
7. TCK-20261123-AN-ENTITY-ITINERARY-IS-READ-FROM-A-RUNS-REPLAY-CHUNKS-EVENTS-AND-DEATH-LEDGER (the agent's text view)
8. TCK-20261224-THE-REVIEW-PAGE-FOLLOWS-A-RUN-THAT-IS-STILL-GOING (page part; its server part is TCK-20261226-THE-SERVER-HANDS-OUT-A-REVIEW-RECORD-WHILE-IT-IS-BEING-WRITTEN, which comes first)

Order: child 3's server side, then 5, then 6 and 7, then 8.

## Out of Scope
- Any change to goal scoring, strategy, cognition, tactical or self-model code, or to the simulation. This is read models and frontend only.
- A new renderer, a new page layout or the HUD design system (parked HUD plan).
- Typed beliefs about other bodies: they do not exist yet (cognition C4). The inspector shows them once C4 lands.
- Showing a saved run in the inspector and chronicle panels. The review page (6) shows saved runs in its own small page.
- An item, price and other party on each trade, unless the existing records already hold them (child 3 finds out).

## Acceptance Criteria
- A reviewer sees the scene on the live server in a gate or review world, without logs and without injected state.
- Every child is done.

## Related Tickets
- TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD
- TCK-20261224-THE-BODY-INSPECTOR-SHOWS-WHY-A-BODY-ACTS-AND-WHAT-IT-BELIEVES
- TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES
- TCK-20261224-THE-MAP-FOLLOWS-ONE-BODY-THROUGH-A-DAY
- TCK-20261224-THE-INSPECTOR-AND-CHRONICLE-PANELS-WAIT-FOR-THE-RENDERING-DECISION
- TCK-20261020-INSPECT-PANEL-READS-A-STATE-SELECTED-SHAPE-THE-BACKEND-DOES-NOT-SERVE
- TCK-20261123-AN-ENTITY-ITINERARY (owner direction; the saved-run side)
- TCK-20260822-EPIC-HUD-CORE-PANEL-WIRING (parked; overlaps, see Implementation Notes)

## Related Docs
- docs/plans/systemic_world/roadmap.md (section 12.6, P0)
- docs/core/state.md
- docs/plans/hud_delivery_roadmap.md

## Related Stored Artifacts
None.

## Related Code Areas
frontend/src/, src/api/, src/observability/live/

## Assumptions / Open Questions
- Observer-only: no player character and no controls that change a body (roadmap section 12.6).
- The web map stays on Canvas with no new renderer dependency; the viewable game is the Godot viewer.

## Durable state, lifecycle and clocks
None. The chronicle's day store is a bounded observability buffer, not simulation state.

## Problem
The map is live, but the inspector panel reads a shape the server does not send, and no page lists the day's events.

## Approach
Wire the existing endpoints and records into the existing page, and add the few missing read models.

## Revert Path
Each child reverts on its own.

## Implementation Notes
- 2026-12-24 (rpg-planner): the HUD roadmap (2026-08-22, parked) says its M1 foundation comes before any panel wiring. P0 goes first: it wires data into today's layout, and the HUD work restyles it later. The HUD tickets stay parked. Whoever restarts them drops what P0 already shipped.

## Test Summary

## Files Changed

## Completion Summary
