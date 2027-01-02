---
status: active
layer: frontend
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-BODY-INSPECTOR-SHOWS-WHY-A-BODY-ACTS-AND-WHAT-IT-BELIEVES
phase: open
date: 2026-12-24
tags: []
---

# TCK-20261224-THE-BODY-INSPECTOR-SHOWS-WHY-A-BODY-ACTS-AND-WHAT-IT-BELIEVES

## Title
The body inspector shows why a body acts and what it believes, from the live server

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
files 9; src 1-150; layers 2

## Request Summary
Hold (#1093 8028516695): frontend work slows until rendering is decided. This ticket is the server side (Scope 2-4, Criteria 1-3 and 6); the panel is in TCK-20261224-THE-INSPECTOR-AND-CHRONICLE-PANELS-WAIT-FOR-THE-RENDERING-DECISION.

Update 2027-01-02: the rendering direction is decided: a Godot viewer (rpg-private#2 8299664388, docs/viewer/viewer_wiring_plan.md). The server side here is needed by any client and goes on unchanged.

Child 2 of TCK-20261224-EPIC-WATCHING-THE-WORLD-LIVE-MAP-BODY-INSPECTOR-AND-CHRONICLE. TCK-20261020-INSPECT-PANEL-READS-A-STATE-SELECTED-SHAPE-THE-BACKEND-DOES-NOT-SERVE closes with TCK-20261224-THE-INSPECTOR-AND-CHRONICLE-PANELS-WAIT-FOR-THE-RENDERING-DECISION (same panel and hook). Sites were read on main 99249d9f9 by a survey (inspected, nothing run). Confirm each against a live server first.

## Scope
1. Moved to TCK-20261224-THE-INSPECTOR-AND-CHRONICLE-PANELS-WAIT-FOR-THE-RENDERING-DECISION (held, #1093 8028516695).
2. **Why it acts**, from existing records: current project kind, objective, status and `ended_by` (`src/core/strategic.py:446-467`), open blockers, last rejected action.
3. **What it believes**, labelled as the body's own belief, never the world's truth: known places with their age, leads with source and certainty, known facts and unknowns, opponent estimates (`src/core/cognition.py`, `src/core/self_model.py`).
4. Each list is bounded, and the payload says when it is cut.

## Out of Scope
- Scope 1 (the panel's data source) and Criterion 4 (its frontend test): moved to TCK-20261224-THE-INSPECTOR-AND-CHRONICLE-PANELS-WAIT-FOR-THE-RENDERING-DECISION, because the owner slowed frontend work until rendering is decided (#1093 8028516695).
- Any change to goal scoring, strategy, cognition, tactical or self-model code, or to the simulation. This is read models and frontend only.
- A new renderer, a new page layout or the HUD design system (parked HUD plan).
- Rejected alternatives for a goal choice: that trace is off by default, and its `winner` is not always the adopted project (`goal_choice_trace.py:11`), so it must not be shown as the reason.

## Acceptance Criteria
1. API test: the detail returns the fields of Scope 2 and 3 for a body that holds them, and empty lists for one that does not.
2. Test: a belief that differs from the world is shown as believed (a remembered place whose resource is gone).
3. Test: the presenter leaves the state unchanged.
4. Moved to TCK-20261224-THE-INSPECTOR-AND-CHRONICLE-PANELS-WAIT-FOR-THE-RENDERING-DECISION (held, #1093 8028516695).
5. CI green; one independent review.
6. Test on a real run: `GET /api/v1/entities/{id}` through the route on the real kernel returns the fields of Scope 2 and 3, shaped by the presenter (no raw domain object). Unit shapes alone do not close this ticket.

## Related Tickets
- TCK-20261224-EPIC-WATCHING-THE-WORLD-LIVE-MAP-BODY-INSPECTOR-AND-CHRONICLE
- TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD
- TCK-20261020-INSPECT-PANEL-READS-A-STATE-SELECTED-SHAPE-THE-BACKEND-DOES-NOT-SERVE
- TCK-20261207-COGNITION-C4-BODIES-HOLD-TYPED-BELIEFS-ABOUT-OTHER-BODIES-AND-TELL-THEM (adds its beliefs here later)

## Related Docs
- docs/plans/systemic_world/roadmap.md (section 12.6, P0)
- docs/core/state.md

## Related Stored Artifacts
None.

## Related Code Areas
src/api/presenters/state_presenter.py, src/api schemas and entity route, frontend/src/components/InspectPanel.tsx, frontend/src/hooks/useSimulation.ts, frontend/src/types/api.ts

## Assumptions / Open Questions
- `known_places` has a one-reader guard (`src/core/cognition.py:401-402`). Read it in the plan and bring me the question if a presenter read is refused. Do not widen the guard yourself.
- The OpenAPI pin may need its generated update.

## Durable state, lifecycle and clocks
None. Read only.

## Problem
Clicking a body shows an empty panel, though the server already holds the answers.

## Approach
Extend the existing detail presenter and point the panel at it.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
