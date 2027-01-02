---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-VIEWER-DOMAIN-GETS-A-PLANNER-SEAT
phase: done
date: 2027-01-02
tags: [ai, process-improvement, governance]
---

# TCK-20270102-THE-VIEWER-DOMAIN-GETS-A-PLANNER-SEAT

## Title
The Godot viewer gets its own domain and a planner seat for the setup work

## Status
DONE

## Tier
hotfix

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 8; src 0; layers 1

## Request Summary
The viewable game is built with Godot, by a domain of its own on host ubuntu (rpg-private#2 8299664388, 8299684740). The seat opens now for setup only (rpg-private#2 8300255602).

## Scope
1. Domain `viewer` in `registries/session_roles.yaml`: the viewer's docs and the older render and HUD plans, which no domain owned.
2. Role `viewer-planner` with card and domain page, and role `viewer-designer`, which brainstorms and designs with the owner; the planner makes the final plan from it (rpg-private#2 8300495759).
3. `docs/viewer/viewer_wiring_plan.md`: how map, HUD, sprites and simulation data connect, one shared core for a finished run and a live game, and the order of work.

## Out of Scope
Viewer code, an implementer role, worker rights (they come when building is opened); the corrections of the older plans and the held tickets (the seat's first work).

## Acceptance Criteria
- `docs/viewer/**` and the older render plans route to `viewer-planner`; `frontend/**`, `src/**` and `visual_assets/**` keep their owners.
- The role card exists and fits the card budget; the session validator and its tests pass.

## Related Tickets
- TCK-20261224-EPIC-WATCHING-THE-WORLD-LIVE-MAP-BODY-INSPECTOR-AND-CHRONICLE

## Related Docs
- docs/viewer/viewer_wiring_plan.md
- docs/guidelines/session_roles/domains/viewer.md

## Related Stored Artifacts
none (hotfix)

## Related Code Areas
registries/session_roles.yaml, tools/sessions/cards/

## Assumptions / Open Questions
The seat uses the normal context reset, not the compaction window; that list needs its own owner decision (#1093 7982978801).

## Durable state, lifecycle and clocks
none

## Problem
The owner chose Godot for the viewable game, but no seat owned it, and the older render and HUD plans belonged to nobody.

## Approach
A new `viewer` domain with a designer and a planner seat, limited to setup, following the platform domain as pattern, and one plan that connects what already exists.

## Revert Path
Revert the commit; nothing reads the new entries but the session tools.

## Implementation Notes
`viewer/**` joins the owned paths when the Godot project is created (the validator refuses a path without a file). No implementer role: a role without work would only be noise until building is opened.

## Test Summary
- `python -m tools.sessions.validate`: 0 findings, 34 roles.
- All session suites and `tests/docs` without slow tests, on the joined branch: 2384 passed, 4 skipped, one expected failure.
- New: `tests/tools/test_session_viewer_domain.py` (routing, unchanged owners, no worker rights, card budget).

## Files Changed
registries/session_roles.yaml, registries/session_decisions.yaml, docs/guidelines/session_roles/domains/viewer.md, docs/viewer/viewer_wiring_plan.md, tools/sessions/cards/session-viewer-planner.md, four test files

## Completion Summary
The viewer domain with a designer and a planner seat exists for setup work; the plan that connects map, HUD, sprites and the review record is in the repository. Building, an implementer role and worker rights stay closed.
