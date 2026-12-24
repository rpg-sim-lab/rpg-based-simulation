---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES
phase: open
date: 2026-12-24
tags: []
---

# TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES

## Title
A day chronicle lists deaths, kills, births and trades with their causes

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
files 10; src 151-400; layers 2

## Request Summary
Hold (#1093 8028516695): frontend work slows until rendering is decided. This ticket is the server side (day store, presenter, route, the death total; Criteria 1-3, 6 and 7); the panel is in TCK-20261224-THE-INSPECTOR-AND-CHRONICLE-PANELS-WAIT-FOR-THE-RENDERING-DECISION.

Child 3 of TCK-20261224-EPIC-WATCHING-THE-WORLD-LIVE-MAP-BODY-INSPECTOR-AND-CHRONICLE. Sites were read on main 99249d9f9 by a survey (inspected, nothing run). Confirm each against a live server first.

## Scope
1. A bounded, typed day store fed from the live event listener, holding only the chronicle's events. The per-body timeline keeps 20 rows, too few for a day.
2. A presenter and a route that give one row per happening:
   - a death with its cause, attacker or hazard; a kill and its `body_died` become one row;
   - a birth with parents or source;
   - a trade as one row (`shop_transaction` and `trade_executed` are both emitted for one trade).
3. Moved to TCK-20261224-THE-INSPECTOR-AND-CHRONICLE-PANELS-WAIT-FOR-THE-RENDERING-DECISION (held, #1093 8028516695).
4. Report whether an accepted trade's update already carries item, price and other party. If yes, show them. If not, show "bought" or "sold" and tell rpg-planner, who files the rest.
5. The death total: `total_deaths` (engine_manager tick loop) counts only ids that leave state.entities, so it stays 0 while dead bodies stay in place (seen at 7 dead of 12 on dungeon_crawl seed 42). Count a body that dies in place, once: a body that dies in place and is removed from state.entities on a later tick is counted once, not twice, and a body that leaves for a reason other than death is not counted as a death (if existing records cannot tell these apart, the plan says so). The page already shows `stats.total_deaths`; this is server work only.

## Out of Scope
- Scope 3 (the sidebar panel) and Criterion 4 (its frontend test): moved to TCK-20261224-THE-INSPECTOR-AND-CHRONICLE-PANELS-WAIT-FOR-THE-RENDERING-DECISION, because the owner slowed frontend work until rendering is decided (#1093 8028516695).
- Any change to goal scoring, strategy, cognition, tactical or self-model code, or to the simulation. This is read models and frontend only.
- A new renderer, a new page layout or the HUD design system (parked HUD plan).
- Changing any emitted event: SimQ and the gate read them.
- The campaign route `/api/v1/chronicle/{campaign_id}`, a different feature with the same word. Use another path.

## Acceptance Criteria
1. Test through the real kernel: a kill, a death by hazard or hunger, a birth and a trade each give one row with its cause, read through the chronicle route as presenter-shaped rows (no raw domain object).
2. Test: the store is bounded, drops the oldest day first, and says so when rows were lost.
3. Test: with the chronicle on and off, the state hash after the same ticks is equal.
4. Moved to TCK-20261224-THE-INSPECTOR-AND-CHRONICLE-PANELS-WAIT-FOR-THE-RENDERING-DECISION (held, #1093 8028516695).
5. CI green; one independent review.
6. Test through the real kernel: `total_deaths` in `GET /api/v1/stats` counts a body that dies in place, once; a body that dies and is removed on a later tick is counted once; a body that leaves for a reason other than death is not counted.
7. Unit shapes alone do not close this ticket: Criterion 1 is the real-run proof.

## Related Tickets
- TCK-20261224-EPIC-WATCHING-THE-WORLD-LIVE-MAP-BODY-INSPECTOR-AND-CHRONICLE
- TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD
- TCK-20261215-SERIALIZED-SIMULATION-EVENTS-DROP-TARGET-ID (saved events; not needed for the live view)

## Related Docs
- docs/plans/systemic_world/roadmap.md (section 12.6, P0)
- docs/core/state.md

## Related Stored Artifacts
None.

## Related Code Areas
src/observability/live/, src/api/ (presenter, route, engine_manager, server), frontend/src/components/EventLog.tsx, Sidebar.tsx

## Assumptions / Open Questions
- INFO events can be dropped when the queue is full. The plan says how the store sees every chronicle event, or how it shows that some were lost.
- Event ids are random, so key rows by tick, kind and body.
- The day store is a reusable mechanism, so the plan gets a design review before code.

## Durable state, lifecycle and clocks
A bounded in-memory day store in the observability layer: written by the event listener, read by the presenter, emptied on world reset. Not simulation state and not checkpointed. A day is a calendar day (`src/core/calendar.py`).

## Problem
The page's event log stays empty, and no view answers what happened today.

## Approach
A small typed day store, one route and one panel.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
