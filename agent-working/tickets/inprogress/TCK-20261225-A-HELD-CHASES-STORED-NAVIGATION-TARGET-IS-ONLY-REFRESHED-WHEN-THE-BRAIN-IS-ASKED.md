---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261225-A-HELD-CHASES-STORED-NAVIGATION-TARGET-IS-ONLY-REFRESHED-WHEN-THE-BRAIN-IS-ASKED
phase: inprogress
date: 2026-12-25
tags: []
---

# TCK-20261225-A-HELD-CHASES-STORED-NAVIGATION-TARGET-IS-ONLY-REFRESHED-WHEN-THE-BRAIN-IS-ASKED

## Title
The stored navigation target of a held chase is only refreshed when the brain is asked

## Status
IN_PROGRESS

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R1

## Estimate
files 2; src 20 lines; layers 1

## Request Summary
While a chase is held, `navigation.target` is written only when the brain is asked again, so it can be up to 8 ticks old. The movement phase follows the live quarry (`MovementCandidateSelector.resolve_live_tracking_target` reads the position of `task.payload["target_id"]`), so the body is not misled; other readers of the stored field see the old tile.

Readers of the stored `navigation.target` (found by reading `src/`):

- Movement, where the live quarry position replaces it or the decided step comes first: `engine/candidate_selector.py` (fallback of the live resolve), `engine/pipeline_phases/movement.py` (the skip of bodies with no target; fallback step target), `engine/movement.py` (arrival check).
- Reads the old tile as a place: `engine/pipeline_phases/interactions.py` (what the body is routed to interact with), `ai/goals/food_observation.py` (the corpse the body is headed for), `strategy/destination_suppression.py` and `systems/strategic_systems/intelligence.py` (suppressed-destination checks, clears and compare-before-write), `systems/strategic_systems/redirection.py` (compare-before-write), `systems/strategic_systems/blocker_lifecycle.py` (a report-only count), `engine/lead_search.py` (whether the body is on its search).
- Reads whether it is set, or another body's target: `strategy/resting_in_place.py`, `engine/positioning.py` and `engine/tactical.py` (an interceptor reads the quarry's target; a quarry that is itself pursuing is aimed at by position), `systems/world_systems/groups.py` (shared target when the leader has no `target_id`), `domains/cooperation/services.py` and `evaluators.py`.
- Writers' own bookkeeping and inspection: `engine/patches.py`, `engine/apply.py`, `observability/hard_law_monitor.py`, `observability/review_record_rows.py`, `observability/live/entity_inspector.py`, `api/presenters/state_presenter.py`.

## Scope
Decide whether the stored target of a held chase is kept current, or whether readers that need the quarry's place read it live.

## Out of Scope
How often the brain is asked.

## Acceptance Criteria
1. No reader that treats the stored target as the quarry's place reads a tile the quarry has left, or the limit is written in `docs/engine/known_limitations.md`.
2. A kernel row holds a chase across ticks with no brain turn and checks the chosen behaviour.

## Related Tickets
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA
- TCK-20261002-COMBAT-OBJECTIVE-TARGETS-ENTITY-VIA-FIXED-POINT-AND-NEVER-TERMINATES

## Related Docs
- docs/engine/known_limitations.md

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/candidate_selector.py
- src/engine/pipeline_phases/movement.py
- tests/mechanic_scenarios/test_entity_target_navigation_tracks_live_position_through_kernel.py

## Assumptions / Open Questions
The age of up to 8 ticks is from the chase traces of the slice 1 work; which of the place readers act on it was not measured.

## Durable state, lifecycle and clocks
`navigation.target` is existing durable state; this ticket decides when it is refreshed.

## Problem
A held chase keeps the tile the quarry stood on at the last brain turn.

## Approach
Refresh the stored target where the live position is already resolved, or read the quarry's place live.

## Revert Path
Revert the commit.

## Implementation Notes
No code. Acceptance point 1 is met by the written limit (`docs/engine/known_limitations.md`, section 4): movement follows the living quarry and the wake on arrival passes the readiness gate. Acceptance point 2 is the scene of TCK-20270101-A-CHASER-THAT-REACHES-ITS-QUARRY-LOSES-A-TICK-BEFORE-IT-STRIKES (a hunter behind a walker in the real kernel).
## Test Summary
Documentation only; the scene is the one of the chase ticket.
## Files Changed
docs/engine/known_limitations.md
## Completion Summary
