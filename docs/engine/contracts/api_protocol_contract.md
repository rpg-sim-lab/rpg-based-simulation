---
status: active
layer: engine
authority: P1
audience: developer
---

# API, Protocol, and Transport Compatibility Contract

This document defines the supported network and system interfaces for the engine.

## 1. REST API Parity
- **Base Path**: `/api/v1`
- **Supported Routes**:
    - `GET /health`: Engine liveness. Returns `status` (`ok` | `degraded` | `unhealthy`), computed
      from the V2EngineManager background tick thread's liveness and last-tick recency, independent
      of operator-pause state. Also returns `version`, `timestamp`, and an `engine` object
      (`thread_alive`, `paused`, `last_tick_age_seconds`, `staleness_threshold_seconds`,
      `errors_total`, `run_id`). HTTP 503 on `unhealthy` (thread dead); HTTP 200 for `ok`/`degraded`.
    - `GET /api/v1/state`: Current simulation summary (tick, entities count, seed).
    - `POST /api/v1/control/pause`: Pause simulation.
    - `POST /api/v1/control/resume`: Resume simulation.
    - `GET /api/v1/world-chronicle/days` and `GET /api/v1/world-chronicle/days/{day}?offset&limit` (limit at most 500): the day chronicle,
      the last 3 days' deaths (with cause and killer or last attacker), births (parents or source) and shop trades (bought or sold), as plain
      rows in tick order. A day is `tick // TICKS_PER_DAY`, as `/stats` world_day. Each day's header gives `covers_from_tick` (the build tick on
      the day a world is built or reset), `source` (`off` when observability mode is OFF: no events exist), row counts, `rows_dropped` by kind
      and `listener_errors`; the day list also gives `days_dropped`, the count of whole days dropped since the world was built or reset. A
      full day (2000 rows) drops trades before deaths and births; a day past the third drops the oldest day whole. A dropped death is still
      remembered for its body, so a later event for that body neither counts a second drop nor makes a row in a later day.
      A cause still `unknown` when a death lands is settled once, from the body's death record or a later event for the body, within the
      next 3 ticks (the record lags by at most a tick); a kill event in that window names the killer over the last attacker. After the window
      nothing changes the row: a cause never settled stays `unknown`, and a row never changes at read time. Paging during a full day that
      evicts a trade shifts later offsets, so a reader can skip or repeat a row.
      Known limits (TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES): a push shaper that raises on a tick drops
      that tick's kills, births, removals and trades before any listener sees them; with `ENABLE_PUSH_EVENT_SHAPERS` not ON while
      `ENABLE_PUSH_EVENT_SHAPERS_PHASE2` is ON, neither the shaper nor the extractor's rollback emits births or mortality removals, so the
      chronicle has none (deaths in place and trades still come); a trade carries only bought or sold, not the shop, item or price; a living
      body removed with a `demographic_mortality` event gets a death row with that event's cause (`unknown` when it names none) but is not
      counted in `total_deaths`.
    - `GET /api/v1/stats` `total_deaths`: each body counted once, when first seen dead (a corpse stays in the state), and only then: a later
      removal of a counted body is not counted again, and a body removed without being seen dead (a living body, or one killed and removed
      in the same tick) is never counted. Nothing in `src` fills `entities_remove` today, so no run removes a body yet.
    - `GET /api/v1/observability/history/runs/{run_id}/review-record?offset&max_bytes`: the run's review record
      (`docs/observability/review_record.md`) from a byte offset, the file's own bytes (`application/x-ndjson`), whole lines only, while the run
      goes or after it. Needs the API key; spends one admission token per call. `max_bytes` is 256 KiB unless given, at most 1 MiB; a first
      line longer than it is sent alone, up to 16 MiB. Headers: `X-Next-Offset`, `X-File-Size`, `X-Record-State` (`open`|`closed`),
      `X-Close-Reason` (`shutdown`|`size_cap`), `X-Idle-Seconds`, `X-Later-Files`. A reader stops when the state is `closed` and the next offset
      equals the file size; a half-written last line gives an empty body and the same offset; a killed run stays `open` and grows idle. 400 for a
      bad run id, a link, or an offset inside a line; 404 for an unknown run or a run without a record; 416 past the end; 422 for bounds. A
      completed run is served as long as its folder exists. The server run's id is `engine.run_id` of `/health`. The `X-` headers are not exposed
      to a cross-origin browser.
- **Map, static and manifest**: `GET /api/v1/map`, `/api/v1/static` and `/api/v1/manifest` exist (`src/api/routes/map.py`, `static.py`, `manifest.py`).

## 2. WebSocket Protocol (BWS)
- **Endpoint**: `ws://[host]:[port]/api/v1/ws`
- **Handshake**: Clients must send `{"type": "handshake", "format": "json" | "msgpack"}` upon connection.
- **Payloads**:
    - **Initial**: Full state summary.
    - **Streaming**: Per-tick entity delta (`changed`/`removed`/`tick`/`events`, plus a
      `snapshot_as_of_tick` field attached per-connection) — not an unconditional full-state
      resend. Suppressed on quiet ticks (no changed/removed entities) except a 20-tick heartbeat.
      `removed` holds a body gone from the world state and, once, a body that died in place: dead
      bodies stay in the state, so a client drops a body on its removal (TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD).
      A client loads the living bodies from the paged `GET /api/v1/entities` on connect.
      See `docs/observability/read_model_service_contract.md`'s `tick_delta` row for the presenter
      chain. Also carries a `region_id` field, always `null` today — reserved, unpopulated wire
      space for the future M3 interest-management epic
      (`TCK-20260821-EPIC-LIVE-MAP-INTEREST-MANAGEMENT`); no server-side filtering reads or acts on
      it yet.
- **Serialization**: Supports JSON and MessagePack (binary).

## 3. Transport & Compression
- **GZip**: Supported for all HTTP responses over 512 bytes.
- **Timeouts**: API server respects standard HTTP timeouts; WebSocket has a 10-second inactivity buffer for queue management.

## 4. Headless Execution
- **CLI Mode**: Fully supported via `python3 -m src cli`.
- **System Service**: The engine is designed to run as a headless system process using `uvicorn` or similar ASGI servers.
- **Non-Interactive**: All configuration is handled via CLI flags, Environment variables, or YAML files.

## 5. Known Divergences
- **Frontend Serving**: The server currently does not mount the `frontend/dist` directory by default; it focuses on the API surface.
- **Redis Dependency**: The engine removes the mandatory Redis requirement for WebSocket streaming, using an in-process `StateBroadcaster` (via `V2EngineManager` listeners).
