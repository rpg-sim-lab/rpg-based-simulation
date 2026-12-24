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

Status: for design review (rpg-planner-ubuntu, then rpg-planner). No code before that review and before #1291 merges.

## Hold
Scope 3 (the panel) and Criterion 4 (its frontend test) are on hold under the owner's frontend slowdown (#1093 8028516695); they live in TCK-20261224-THE-INSPECTOR-AND-CHRONICLE-PANELS-WAIT-FOR-THE-RENDERING-DECISION. This plan is server side only: day store, presenter, route, death total; Criteria 1-3, 6, 7. The route serves plain typed rows for any renderer, nothing shaped for the present sidebar.

## Facts this plan rests on (verified in code on origin/main eb890eaf2)
- The kernel calls every external event listener with the tick's full generated event list (kernel `_phase_observability` step 4), after the recorder and independent of it. The recorder's backpressure drops (PRESSURE samples INFO 1 in 5, DEGRADED drops INFO, SURVIVAL drops all) affect only its file, stream and SimQ path, not a listener.
- With observability mode OFF (`SIM_OBS_MODE`/`RPG_OBS_MODE`; default LIGHT) the phase returns early: no events at all.
- Events used, all INFO: `body_died` (on `combat.alive` True to False; payload kind, kind_group, cause, last_attacker_id, hazard_kind), `entity_killed` (victim, payload killer_id; same tick as the KILL), `demographic_mortality` (an alive body removed via `entities_remove`; payload kind, cause, last_attacker_id, hazard_kind), `demographic_birth` (payload kind, source, parent_ids, rule_kind, rule_id, source_corpse_id), `shop_transaction` and `trade_executed` (both emitted for each accepted SHOP_BUY/SHOP_SELL; payload only `{kind}`).
- `SimulationEvent.event_id` is `uuid4().hex` and timestamps are wall clock: not usable as keys.
- The websocket delta's `events` is always empty; the per-body timeline holds 20 (store) or 200 (EntityState.timeline) rows; `recent_world_events` holds world-emergence events, not these. Nothing existing holds a day.
- A day is `tick // TICKS_PER_DAY` (calendar, 2400), the same as `/stats` world_day. `world_time` can lag `tick` on one kernel path, so the chronicle keys days by tick to agree with `/stats`.
- `body_died` can carry cause "unknown" on the tick a hazard death lands, because the lifecycle record can lag `combat.alive` by a tick (event_shapers note).

## Answers to the planner's questions
1. How the store sees every chronicle event, or shows losses. It listens through `V2EngineManager.add_event_listener`, which gets the full list whatever the recorder drops. Losses it cannot avoid are shown, per day, in the day header:
   - `source: "off"` when observability mode is OFF (no events exist); `"on"` otherwise;
   - `covers_from_tick`: the first tick the store saw in that day (a server start or reset mid-day gives a partial day);
   - `rows_dropped` by kind, when the bound below drops a row;
   - `listener_errors`: count of batches the store failed to read (caught and counted, never raised into the tick).
2. The bound and what is dropped first. At most `MAX_DAYS = 3` days and `MAX_ROWS_PER_DAY = 2000` rows a day (read-model sizes, module constants like MAX_ENTITY_PAGE; not gameplay tuning). A new day past 3 drops the oldest day whole, and the store keeps a count of whole days dropped. Inside a full day, a new death or birth evicts that day's oldest trade; when no trade is left, or the new row is a trade, the new row is dropped. Every drop is counted by kind. Deaths and births are rarer and matter more than trades, so trades go first.
3. Row keys. `"{tick}:{kind}:{body_id}:{n}"`, with n the row's ordinal among rows of the same tick, kind and body in that tick's batch. The batch order is deterministic: shapers walk sorted ids or update order. Criterion 1's test checks that two runs of the same seed give the same keys.
4. What an accepted trade's update carries. Per trade, nothing past bought or sold. `IntentResult` keeps `transaction_id`, `source_kind` and `source_id` (the shop); the merged `InventoryUpdate` sums all of a tick's transfers; the per-trade `ResourceTransferIntent` (items, gold, price multiplier) is cleared after resolution; and both trade events carry only `{kind}`. The row shows "bought" or "sold" and the body; I tell rpg-planner, who files the rest. Every trade is a body against a shop: there is no body-to-body trade.

## Design
- `src/api/chronicle_day_store.py` (new): `ChronicleDayStore`, read-model state only, with a lock (the listener runs on the engine thread; routes read on request threads). `record(events)` keeps only the event types above and turns them into typed `ChronicleRow`s:
  - `ChronicleRow(key, day, tick, kind: "death" | "birth" | "trade", body_id, cause, other_body_id, hazard_kind, parent_ids, source, side: "bought" | "sold" | None)`;
  - a kill and its `body_died` (same tick, same victim) become one death row with `other_body_id` = the killer;
  - `demographic_mortality` is a death row;
  - `shop_transaction` gives the trade row and `trade_executed` is ignored, so a trade is one row.
- `ChronicleDay(day, rows, covers_from_tick, rows_dropped, source, listener_errors)`; `clear()` empties it.
- V2EngineManager `_build` makes a new store and registers its listener, so a reset starts empty and the listener survives the rebuilt kernel. Reads go through the manager.
- Presenter `src/api/presenters/chronicle_presenter.py`: plain dicts from rows, with a cause "unknown" filled from the live body's `lifecycle.death_record` when present, read under the state lock; read only. No domain object leaves it.
- Route `src/api/routes/world_chronicle.py`, under the existing API-key auth, typed response schemas. The path is not `/chronicle/...`, which the campaign route holds:
  - `GET /api/v1/world-chronicle/days`: the days held, each with header and row counts;
  - `GET /api/v1/world-chronicle/days/{day}?offset&limit`: that day's rows in key order, paged (limit at most 500).
- Death total (Scope 5), in the manager's tick loop:
  - keep `_counted_dead: set[int]`; after each tick, every body with `combat.alive` False that is not in the set is counted and added;
  - a removed id already in the set is not counted again and leaves the set;
  - a removed id not in the set is counted only if this tick's events hold a `demographic_mortality` for it (the store's listener notes those ids);
  - any other removal is not a death;
  - the set is cleared with the counters on reset.
  - Limit: with observability OFF there are no events, so an alive body removed by mortality is not counted. Nothing writes `entities_remove` today, so this path has no producer yet; the existing records do tell a mortality removal apart from any other removal.

## Tests
- Criterion 1, real kernel, read through the route (presenter-shaped rows, no domain object):
  - a kill gives one death row with killer and cause;
  - a hazard or hunger death gives a row with its cause;
  - a birth gives a row with parents or source;
  - a shop trade gives one row, "bought" or "sold";
  - two runs of the same seed give the same keys.
  The scenarios use existing gate or review worlds, or seeded small worlds, no injected state; I name each world in the test.
- Criterion 2, unit: the oldest day drops first and its count shows; in a full day trades go before deaths and births; every drop is counted by kind; observability OFF shows `source: "off"`.
- Criterion 3: the same ticks with and without the store's listener give an equal canonical state hash.
- Criterion 6, real kernel through `GET /api/v1/stats`:
  - a body that dies in place is counted once;
  - a body that dies and is removed on a later tick is counted once (removal through a test-built StateUpdate on a real kernel, since nothing writes it in a run);
  - a removal with no mortality event is not counted.
- Existing: tests/unit/api read-model and route tests, tests/api/test_paged_logic.py.

## Docs
- docs/engine/contracts/api_protocol_contract.md: the route and its loss fields.
- docs/observability/read_model_service_contract.md: the store.
- Parity rows: none planned; I would name any in the PR body (not editing the ledger, as asked).

## Out of scope (from the ticket)
No simulation, cognition or emitted-event change; no frontend file. Adding a shop id or item to the trade events is an event change, so I report it to rpg-planner instead.
