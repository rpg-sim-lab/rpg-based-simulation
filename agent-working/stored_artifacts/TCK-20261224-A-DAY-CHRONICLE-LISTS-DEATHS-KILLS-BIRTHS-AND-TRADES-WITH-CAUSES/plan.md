---
status: active
layer: observability
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES
phase: open
date: 2026-12-24
tags: []
---

# Plan (server side): TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES

Status: revision 2 for design review (rpg-planner-ubuntu, then rpg-planner), after rpg-planner-ubuntu's review of revision 1 (d0cb1710a): items 1-8 below are taken in. rpg-planner: FITS with one change (late cause settled into the stored row), taken in below; the `shapers` field is out (rpg-planner-ubuntu's correction). #1291 is merged. Code may start.

## Hold
Scope 3 (the panel) and Criterion 4 (its frontend test) are on hold under the owner's frontend slowdown (#1093 8028516695); they live in TCK-20261224-THE-INSPECTOR-AND-CHRONICLE-PANELS-WAIT-FOR-THE-RENDERING-DECISION. This plan is server side only: day store, presenter, route, death total; Criteria 1-3, 6, 7. The route serves plain typed rows for any renderer, nothing shaped for the present sidebar.

## Facts this plan rests on (verified in code on origin/main eb890eaf2)
- The kernel calls every external event listener with the tick's full generated event list (kernel `_phase_observability` step 4), after the recorder and independent of it. The recorder's backpressure drops (PRESSURE samples INFO 1 in 5, DEGRADED drops INFO, SURVIVAL drops all) affect only its file, stream and SimQ path, not a listener.
- With observability mode OFF (`SIM_OBS_MODE`/`RPG_OBS_MODE`; default LIGHT) the phase returns early: no events at all.
- Kills, births, removals and trades come from the push shapers (default ON). With `ENABLE_PUSH_EVENT_SHAPERS` not ON, the extractor's rollback branches emit trades instead (extraction/economy.py), and births and removals fall back under `ENABLE_PUSH_EVENT_SHAPERS_PHASE2` (extraction/lifecycle.py). If a shaper raises, the kernel logs it and delivers that tick without its events.
- The kernel calls listeners only for a tick that has events, and economy alerts call the same listeners as a second batch in a tick.
- `V2EngineManager._event_listeners` belongs to the manager and survives `_build` (the kernel is handed the same list).
- Events used, all INFO: `body_died` (on `combat.alive` True to False; payload kind, kind_group, cause, last_attacker_id, hazard_kind), `entity_killed` (victim, payload killer_id; same tick as the KILL), `demographic_mortality` (an alive body removed via `entities_remove`; payload kind, cause, last_attacker_id, hazard_kind), `demographic_birth` (payload kind, source, parent_ids, rule_kind, rule_id, source_corpse_id), `shop_transaction` and `trade_executed` (both emitted for each accepted SHOP_BUY/SHOP_SELL; payload only `{kind}`).
- `SimulationEvent.event_id` is `uuid4().hex` and timestamps are wall clock: not usable as keys.
- The websocket delta's `events` is always empty; the per-body timeline holds 20 (store) or 200 (EntityState.timeline) rows; `recent_world_events` holds world-emergence events, not these. Nothing existing holds a day.
- A day is `tick // TICKS_PER_DAY` (calendar, 2400), the same as `/stats` world_day. `world_time` can lag `tick` on one kernel path, so the chronicle keys days by tick to agree with `/stats`.
- `body_died` can carry cause "unknown" on the tick a hazard death lands, because the lifecycle record can lag `combat.alive` by a tick (event_shapers note).

## Answers to the planner's questions
1. How the store sees chronicle events, or shows losses. It listens through `V2EngineManager.add_event_listener`, which gets each delivered batch whatever the recorder drops. It does not see every event: the header shows what it can know, and the doc states what it cannot.
   - `source: "off"` when observability mode is OFF (no events exist); `"on"` otherwise;
   - `covers_from_tick`: set by the manager, not the listener (listeners are called only for ticks with events): the build tick for the day the world is built or reset in, else the day's first tick; the manager's tick loop opens the current day, so it is listed even with no rows;
   - `rows_dropped` by kind, when the bound below drops a row;
   - `listener_errors`: count of batches the store failed to read (caught and counted, never raised into the tick).
   - Limits (doc): a shaper that raises on a tick drops that tick's shaper events before any listener; the store cannot see that. Checked in code (first code commit): (a) the mixed setting (`ENABLE_PUSH_EVENT_SHAPERS` not ON, `_PHASE2` ON) loses births and mortality removals: the kernel runs no shaper at all, and the extractor's rollback for those two is gated on PHASE2 being off; deaths in place (`body_died`, extractor, ungated) and trades (rollback on the main flag) still come. Written as a limit. (b) A kill on the rollback path emits `combat_kill` (attribute `killer_id`) on the `lifecycle.active` transition, which can be a tick after `body_died`; the row builder reads it as a kill and the store merges a later kill into the body's existing death row, so a kill still gives one death row with its killer; without any kill event the death's `last_attacker_id` stands in. No limit needed.
2. The bound and what is dropped first. At most `MAX_DAYS = 3` days and `MAX_ROWS_PER_DAY = 2000` rows a day (read-model sizes, module constants like MAX_ENTITY_PAGE; not gameplay tuning). A new day past 3 drops the oldest day whole, and the store keeps a count of whole days dropped. Inside a full day, a new death or birth evicts that day's oldest trade; when no trade is left, or the new row is a trade, the new row is dropped. Every drop is counted by kind. Deaths and births are rarer and matter more than trades, so trades go first.
3. Row keys. `"{tick}:{kind}:{body_id}:{n}"`, with n the row's ordinal among rows of the same tick, kind and body in that tick. The key is an identity, never a sort order: rows are ordered by (tick, position in the tick's batches), stored as typed fields, because the string "10:..." sorts before "9:...". The batch order is deterministic: shapers walk sorted ids or update order. Criterion 1's test checks that two runs of the same seed give the same keys.
4. What an accepted trade's update carries. Per trade, nothing past bought or sold. `IntentResult` keeps `transaction_id`, `source_kind` and `source_id` (the shop); the merged `InventoryUpdate` sums all of a tick's transfers; the per-trade `ResourceTransferIntent` (items, gold, price multiplier) is cleared after resolution; and both trade events carry only `{kind}`. The row shows "bought" or "sold" and the body; I tell rpg-planner, who files the rest. Every trade is a body against a shop: there is no body-to-body trade.

## Design
- Row builder `src/observability/live/chronicle_rows.py` (new): a pure function `chronicle_rows(events, ordinal_start) -> list[ChronicleRow]` from SimulationEvents to typed rows, with no import from `src/api`, so a saved run can feed the same rows later (epic). It keeps only the event types above:
  - `ChronicleRow(key, day, tick, seq, kind: "death" | "birth" | "trade", body_id, cause, other_body_id, hazard_kind, parent_ids, source, side: "bought" | "sold" | None)`, with `seq` the position in the tick;
  - a kill and its `body_died` (same tick, same victim) become one death row with `other_body_id` = the killer;
  - `demographic_mortality` is a death row;
  - `shop_transaction` gives the trade row and `trade_executed` is ignored, so a trade is one row.
- Day store `ChronicleDayStore` (same package, no `src/api` import): read-model state only, with a lock (the listener runs on the engine thread; routes read on request threads).
  - It calls the row builder, carrying `seq` across a tick's second batch (economy alerts), and holds `ChronicleDay(day, rows, covers_from_tick, rows_dropped, source, listener_errors)`.
  - `open_day(tick)` and `clear(build_tick)` are called by the manager.
  - Late cause, settled once: rows whose cause is "unknown" are kept on a short pending list. On each of the next ticks the manager's tick loop passes, under its state lock, each pending body's `lifecycle.death_record` (cause, hazard_kind, attacker) to `settle(...)`, which writes them into the stored row once; after `SETTLE_TICKS` = 3 ticks (the record lags by at most one tick; named in the doc) or once the body is gone the row leaves the list and stays as it is. A past day never changes with the corpse's fate.
- V2EngineManager:
  - creates the store and registers its listener ONCE in `__init__`, before `_build()`;
  - `_build` only calls `clear(build_tick)`, so a reset neither adds a listener nor keeps an old store recording;
  - the tick loop calls `open_day(tick)`. Reads go through the manager.
- Presenter `src/api/presenters/world_chronicle_presenter.py` (`chronicle.py` there is the campaign chronicle's): plain dicts from stored rows only, no state read and no state lock. No domain object leaves it. A row whose cause was never settled says "unknown".
- Route `src/api/routes/world_chronicle.py`, under the existing API-key auth, typed response schemas. The path is not `/chronicle/...`, which the campaign route holds.
  - `GET /api/v1/world-chronicle/days`: the days held, each with its header and row counts; the current day is listed even with no rows.
  - `GET /api/v1/world-chronicle/days/{day}?offset&limit`: that day's rows in (tick, seq) order, paged (limit at most 500).
  - Doc sentence: a full day that evicts a trade shifts later offsets, so a reader paging during it can skip or repeat a row.
- Death total (Scope 5), in the manager:
  - keep `_counted_dead: set[int]`, seeded in `_build` with every body already dead in the built state (not a death of this run);
  - after each tick, every body with `combat.alive` False that is not in the set is counted and added;
  - a removed id already in the set is not counted again and leaves the set;
  - a removed id never seen dead is not counted, `demographic_mortality` or not (that event fires for any living body removed without a combat update); the store notes no ids for the total.
  - Limits: a living body removed with a `demographic_mortality` event still gets a death row (cause from the event, else "unknown") but no count; a body killed and removed in the same tick is not counted. Nothing in src fills `entities_remove` today, so no run removes a body yet.

## Tests
- Criterion 1, real kernel, read through the route (presenter-shaped rows, no domain object):
  - a kill gives one death row with killer and cause;
  - a hazard or hunger death gives a row with its cause;
  - a birth gives a row with parents or source;
  - a shop trade gives one row, "bought" or "sold";
  - two runs of the same seed give the same keys.
  A starting world may be staged for a birth or a shop; no event or row is injected. I name each world in the test.
- Criterion 2, unit:
  - the oldest day drops first and its count shows;
  - in a full day, trades go before deaths and births;
  - every drop is counted by kind;
  - observability OFF shows `source: "off"`;
  - rows of ticks 9 and 10 come back in tick order;
  - the current day is listed with no rows, and its covers_from_tick is the build tick after a reset.
- Reset: after two resets, one death still gives one row, and the manager's listener count is unchanged.
- Row builder: a unit test on plain events, run with no `src/api` import.
- Late cause: an unknown cause is settled from the death record, the body is then removed, and the row still has its cause.
- Criterion 3: the same ticks with and without the store's listener give an equal canonical state hash.
- Criterion 6, real kernel through `GET /api/v1/stats`:
  - a body that dies in place is counted once;
  - the real-kernel /stats test covers the death in place; "removed later" (counted once) and "a living body removed, mortality event or not, is not counted" stay unit tests on the manager, because nothing in src fills `entities_remove` today, so no real run can remove a body;
  - a body already dead when the world is built or reset is not counted.
- Existing: tests/unit/api read-model and route tests, tests/api/test_paged_logic.py.

## Docs
- docs/engine/contracts/api_protocol_contract.md: the route, its header fields, the shaper-raise limit, the paging sentence, and that a cause is settled once, never at read time.
- docs/observability/read_model_service_contract.md: the store, and one line: `total_deaths` does not use DeathLedger (it counts by cause but a profile can switch it off), so the two are not to be merged.
- Parity rows: none planned; I would name any in the PR body (not editing the ledger, as asked).

## Out of scope (from the ticket)
No simulation, cognition or emitted-event change; no frontend file. Adding a shop id or item to the trade events is an event change, so I report it to rpg-planner instead.

## Review fixes (rpg-planner-ubuntu review of a9d68617f)
1. `total_deaths` counts a body only when first seen dead; `DeathTally.observe` and the store no longer take or produce mortality ids (the `demographic_mortality` branch counted any living body removed). Chronicle rows from `demographic_mortality` are kept.
2. `_merge_death` applies the `SETTLE_TICKS` window: a later event for the body past it changes nothing (a cause 490 ticks later had rewritten "unknown").
3. A manager test fails if `settle_pending` is dropped from `_after_tick_records`.
4. A death dropped from a full day is still remembered for its body, so its later kill neither counts a second drop nor makes a row in the next day.
5. A kill event's `killer_id` is the attacker of the lethal hit; `last_attacker_id` is the death record's stand-in. Inside the window a later kill event now names the killer over the stand-in (`ChronicleRow.other_is_killer`, not presented).
6. Doc limit: an old-age death leaves `combat.alive` true (TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE), so no row and no count, or both later under another cause.
7. `days_dropped` documented; the test_engine_manager.py module docstring no longer describes the old id comparison.
