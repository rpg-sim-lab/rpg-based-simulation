---
status: active
layer: observability
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261224-EVENTS-LOST-BY-THE-REDIS-STREAM-ADAPTER-ARE-NOT-COUNTED-ON-THE-METRICS-PORT
tags: [observability]
---

# Plan: count the events the Redis stream adapter loses, and log an outage in a few lines

Source read at 14ed16c06; nothing was run except the import check in "Facts".

## Facts
- The API process publishes through one adapter, the singleton in `src/observability/stream/factory.py`. It is created on the first publish or the first stream-health request. Only `EventRecorder` and the stream-health route ask for it.
- `compose.yaml` runs the ai_worker as `src.observability.anomaly.worker`, a stream reader, and no publisher was found in it. It needs no counter.
- `V2EngineManager.__init__` builds the one registry that port 9109 and the authenticated `/metrics` both serve.
- Importing `src.engine.kernel`, `src.observability.event_recorder` or `src.observability.stream` does not load `prometheus_client` today. That must stay so.
- `_send_to_redis` calls `_connect` for every event while offline, and `_connect` logs each failure. That is the 184 warnings of the drill.
- The worker thread adds to `dropped_count` without the queue lock while the publishing thread adds under it, so an increment can be lost.

## Changes
1. `src/observability/stream/factory.py`: add `peek_event_stream_adapter() -> Optional[EventStreamAdapter]`. It returns the current singleton or None, never creates one, and does not take `_lock` (creation holds that lock through a connect of up to 1 s, and a scrape must not wait for it).
2. New `src/observability/stream/publish_metrics.py`: `StreamPublishCollector(adapter_source: Callable[[], Optional[EventStreamAdapter]])` with `collect()`. It yields two `CounterMetricFamily`, no labels:
   - `sim_stream_events_published_total`: events the Redis stream adapter sent.
   - `sim_stream_events_dropped_total`: events it lost (offline, publish error, full queue).
   Both read 0 when there is no adapter yet or the adapter is not a `RedisStreamAdapter`, so the first loss is visible to `increase()`. `collect()` reads the two attributes only; it must not call `health()`, which pings Redis.
   `src/observability/stream/__init__.py` must not import this module (AC 3).
3. `src/api/engine_manager.py`: register `StreamPublishCollector(peek_event_stream_adapter)` on `_metrics_registry`, next to the existing collector. `metrics_port.py` needs no change.
4. `src/observability/stream/adapters.py`:
   - Every `dropped_count += 1` happens under `_queue_lock`. `publish` already holds it in its full-queue branch; the lock is not reentrant, so take it only at the sites that do not.
   - New constructor parameter `offline_warning_interval_s: float = 60.0`.
   - Outage log state, touched only by `__init__` and the worker thread. Order at every failure: count the event first (under `_queue_lock`), release the lock, then call the log helper. The connect in `__init__` counts nothing.
   - A failed connect, a missing redis library and a failed `xadd` are outage failures and go through the one helper. Nothing else is logged per attempt; this replaces the three log calls of today.
   - At most one "offline" WARNING per interval, whether it opens an outage or repeats: the cause, the number lost since the last line, and the number lost in the outage.
   - Recovery is the first successful `xadd`, not a successful ping. Redis can answer a ping and refuse the write (out of memory, read-only), and then a line per event would come back. One WARNING with the outage length and the total lost, only if this outage had an "offline" line. That bounds a connection that flaps: an outage that opens and closes inside the interval logs nothing, and its losses are carried into the next line.
   - Total lost: at each successful send, if an outage was open, add `dropped_count` minus its value at the previous successful send to the carried number; then store the new value. So full-queue drops during the first blocked send count, and full-queue drops made while Redis was healthy do not.
   - The worker acts on the result of `_connect()` and a local reference to the client. Today it reads `_connected` again after connecting, and `health()` on another thread can set it False in between: the event is then lost with no line.
   - Build the payload before the `xadd`. An event that cannot be serialised is counted and logged on its own, at most once per interval, and is not an outage.
   - `health()` keeps its keys and values.
5. Docs: `docs/observability/prometheus_metrics.md` gets the two rows and says that they are read from the adapter at scrape time, not from the tick snapshot. `docs/runbooks/redis-down.md`: check 3 and "What is lost" name `increase(sim_stream_events_dropped_total[15m])` and the recovery line.

6. `docs/performance/wall_clock_inventory.{md,json}`: regenerate with their tool, never by hand; the new clock reads make them stale and `tests/tools/test_perf_inventories_committed_in_sync.py` fails otherwise.

## Scope guards
- No alert rule, no dashboard, no replay, no change to the eviction policy.
- Not changed, said in the ticket: events still queued when the adapter closes are not counted; nothing scrapes the process after that.
- `src/observability/readiness/harness.py` and `tests/integration/test_observatory_stream_outage.py` build the adapter with `__new__` and set fields by hand. They call only `publish` and `health`, so neither of those may read the new fields.
- Do not touch `src/observability/shapers/combat.py` (an open rpg branch).

## Key, lifecycle and seams
- Key: none; one pair of counters per process. Lifecycle: starts with the adapter, ends with the process or `reset_event_stream_adapter()`. Prometheus reads a fall to 0 as a counter reset.
- Seams called from outside their module: `peek_event_stream_adapter() -> Optional[EventStreamAdapter]`; `StreamPublishCollector(adapter_source)` with `collect() -> Iterator[Metric]`.

## Acceptance criteria map
AC 1: changes 1 to 3, tests 1 to 4. AC 2: change 4, tests 5 to 8 and 11 to 13. AC 3: change 2, test 9.

## Revert
Revert the commit. No stored data.

## Reviews (2027-01-01)
Design-fit: FIT. Rule review: APPROVED_WITH_NOTES; its seven notes are in the text above and in test_plan.md.
