---
status: historical
layer: frontend
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD

## Title
The live map shows every living body from the first message and drops a body that dies

## Status
DONE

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
- overlap scan: 2 hits, none duplicate (TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES and TCK-20261224-THE-MAP-FOLLOWS-ONE-BODY-THROUGH-A-DAY are later steps of the same epic that build on this map)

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
- Live check before the fix (acceptance 3): `python -m src serve --seed 42`, world dungeon_crawl, ticks 99-2996. The first websocket message was a summary with no bodies; 7 of 12 bodies died in place and none was ever sent in `removed`. Nothing in src writes `entities_remove`, so dead bodies stay in state.entities.
- The pin in test_read_model_cache.py ("removed = gone from state") kept a port premise that is false: TCK-20260821-WS-ENTITY-DELTA-BROADCAST assumed a death pops the body, as V1's snapshot dropped the dead. rpg-planner-ubuntu decided the change to "a body dead in place is reported removed exactly once" (2026-12-24); the reason is in the test docstring.
- Read-model only: ReadModelCache keeps the ids it reported dead, so a later change (loot, decay) or a full scan does not send them again; a body that lives again is `changed`. The set is cleared with the cache and on V2EngineManager reset (reset reuses ids; before this, reset cleared nothing in the cache).
- Client: the first load pages GET /api/v1/entities for living bodies, starting on the first websocket message (the server listens for ticks only after it reads the handshake); deltas arriving meanwhile are applied after it in order; a reconnect replaces the map; a failed page closes the socket and the reconnect loads again.
- Fresh-eyes review (APPROVE_WITH_NOTES) fixes: load on the first message, not on open; a client whose 10-slot queue overflows is closed (code 1013) so it reloads instead of silently losing a removal; a test that reset clears the ids.
- Known limits (in docs/engine/contracts/frontend.md): offset paging assumes no body is popped between pages (nothing pops today); a server reset does not reach a connected client until it reconnects; the status stays SYNCING after a load with no delta (as before).
- Test-only, planner-asked: test_stats_counters_non_decreasing_across_ticks samples until three spawns are counted under one timeout (waiting for three separate rises hung when two spawns fell between polls).
- Live check after the fix: same world and seed, ticks 35-2971: 7 dead bodies each sent in `removed` once, none left drawn; all 5 living bodies drawn.

## Test Summary
- pytest tests/unit/api/ tests/api/test_ws_protocol.py tests/api/test_paged_logic.py tests/integration/optimization/test_force_full_scan_dirty_set_completeness.py tests/unit/core/test_occupation_field.py: 173 passed.
- vitest full frontend suite: 31 files, 376 passed; eslint 0, tsc 0.
- codebase.health check OK; parity-ledger schema check OK.
- The flaky stats-counter test: 5 of 5 passes after the fix.

## Files Changed
- src/api/read_model_cache.py, src/api/engine_manager.py, src/api/presenters/state_presenter.py, src/api/ws/stream.py
- frontend/src/hooks/liveMapEntities.ts (new), frontend/src/hooks/useSimulation.ts
- tests/unit/api/test_read_model_cache.py, tests/unit/api/test_engine_manager.py, tests/unit/api/test_ws_tick_enqueuer.py (new), frontend/src/test/useSimulation.test.tsx
- docs/engine/contracts/frontend.md, docs/engine/contracts/api_protocol_contract.md, docs/parity_ledger/infrastructure.yaml (INFRA-388)

## Completion Summary
A body that dies in place now leaves the live map once (read-model only), and the map holds every living body from connect and reconnect through the paged list. Acceptance 1-3 met (API test, frontend test, live check on dungeon_crawl seed 42 before and after); acceptance 4 is CI on the PR plus the fresh-eyes review (APPROVE_WITH_NOTES, its should-fix items fixed here). Known limits are in docs/engine/contracts/frontend.md.
