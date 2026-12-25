---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES

## Title
A day chronicle lists deaths, kills, births and trades with their causes

## Status
DONE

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
   Changed in review (2026-12-24): the real-kernel /stats test covers the death in place; 'removed later' and 'left, not dead' stay unit tests because nothing in src fills entities_remove today, so no real run can remove a body.
7. Unit shapes alone do not close this ticket: Criterion 1 is the real-run proof.

## Related Tickets
- TCK-20261224-EPIC-WATCHING-THE-WORLD-LIVE-MAP-BODY-INSPECTOR-AND-CHRONICLE
- TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD
- TCK-20261215-SERIALIZED-SIMULATION-EVENTS-DROP-TARGET-ID (saved events; not needed for the live view)

## Related Docs
- docs/plans/systemic_world/roadmap.md (section 12.6, P0)
- docs/core/state.md

## Related Stored Artifacts
`agent-working/stored_artifacts/TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES/`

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
- Server side only (the panel waits under the owner's frontend slowdown). Design as in the plan (staging_artifacts), reviewed FITS by rpg-planner with one change: a late cause is settled once into the stored row (within SETTLE_TICKS = 3), never at read time.
- Code checks asked for in review:
  - mixed flags (ENABLE_PUSH_EVENT_SHAPERS not ON, PHASE2 ON) lose births and mortality removals (no shaper runs; the extractor's rollback for those is gated on PHASE2 off): a doc limit;
  - a rollback-path kill emits combat_kill, possibly a tick after body_died; the store merges it into the body's death row, so one row with its killer: no limit.
- total_deaths now counts a body once when first seen dead; the old entity-id diff missed every death in place. A body removed without being seen dead is never counted (review fix 1 dropped the demographic_mortality branch, which fired for any living body removed without a combat update). This changed the old unit test that counted any removal as a death (criterion 6). It does not use the DeathLedger (a profile can switch it off).
- Two kinds for the owner's scenario rule (#1093 8030177117): goblin (hazard) and orc (killed by the goblin), checked at the end in served rows and total_deaths.
- tests/helpers/scenario.py run_with_control did not fit: it builds its own Kernel with no way to attach event listeners and no per-tick hook given the kernel and the pre-tick entity ids (told to testing-planner).
- Process slip (2026-12-24, between about 17:35 and 17:50 local, a ~70 s window during the test subagent's last run): the subagent deleted run_* folders created in that window under this worktree's data/runs without filtering by id, not through done_checker --clean-data-runs; the two kept runs are intact. Subagents now get the rule: runs are deleted only by id through done_checker --clean-data-runs.
- Trades carry only bought or sold (no shop, item or price): rpg-planner files that separately.
- Review fixes (rpg-planner-ubuntu, review of a9d68617f; listed in the plan's "Review fixes"):
  1. DeathTally.observe(before_ids, state) counts only bodies first seen dead; ChronicleDayStore.mortality_ids and its mortality set are gone. demographic_mortality still makes a death row (a removed living body gets a row, cause "unknown" when the event names none, and no count: a doc limit).
  2. ChronicleDayStore._merge_death ignores a later event for the body past SETTLE_TICKS.
  3. A manager test runs the after-tick step and fails if settle_pending is dropped from _after_tick_records.
  4. _add records the body's death key before the full-day check, so a dropped death is remembered.
  5. The kill event's killer_id is the attacker of the lethal hit (event_shapers / extraction combat read the KILL update's attacker); last_attacker_id is the death record's stand-in. ChronicleRow.other_is_killer (not presented) lets a later kill event inside the window name the killer over the stand-in; a second kill event does not replace a killer.
  6. Doc limit: an old-age death leaves combat.alive true (TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE).
  7. days_dropped documented in the API contract; test_engine_manager.py's module docstring updated.

## Test Summary
Result: 46 passed in the three chronicle files; 339 passed in tests/unit/api + tests/api (not slow); 0 failed (after the review fixes).
- Review fixes, each test checked to fail with its fix reverted: test_a_later_event_past_the_settle_window_changes_nothing (2), test_after_a_tick_an_unknown_death_cause_is_settled_from_the_death_record (3), test_a_dropped_death_is_remembered_so_a_later_kill_is_neither_dropped_again_nor_moved_to_the_next_day (4), test_a_later_kill_event_names_the_killer_over_the_last_attacker (5); test_total_deaths_never_counts_a_living_body_removed_even_with_a_mortality_event replaces the old mortality-count test (1).
- tests/unit/observability/test_chronicle_store.py: 19 passed (row builder, bounds, order, late cause, settle window, dropped death, killer, no src/api import).
- tests/unit/api/test_engine_manager.py: 19 passed (death total cases, after-tick settle, two resets keep one listener).
- tests/unit/api/test_world_chronicle_route.py: 8 passed, real kernel through the routes (kill, two kinds, hazard, birth, sale, same keys, /stats, unchanged canonical state hash).
- First round, before the review fixes: tests/unit/api + tests/api (not slow): 329 passed; the HTTP surface fixture was regenerated for the two new routes (checked: nothing else changed); test_observability_websocket timed out once under load ~9 and passed alone in 11.5 s.
- Code health OK; import contracts 0 broken.

## Files Changed
- src/observability/live/chronicle_rows.py, src/observability/live/chronicle_store.py (new)
- src/api/death_tally.py, src/api/routes/world_chronicle.py, src/api/presenters/world_chronicle_presenter.py (new); src/api/engine_manager.py, src/api/server.py
- tests: the three files above; tests/fixtures/api_server_http_surface.json
- docs/engine/contracts/api_protocol_contract.md, docs/observability/read_model_service_contract.md
- agent-working/staging_artifacts/TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES/plan.md (review fixes section; total_deaths text corrected)

## Completion Summary

Merged as #1310. Criteria 1, 2, 3, 6 and 7 rechecked on main on 2026-12-25 (46 passed); 4 and the panel part moved to the held panels ticket. The old-age limit of review fix 6 is removed by TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE.
