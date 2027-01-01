---
status: active
layer: observability
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261224-EVENTS-LOST-BY-THE-REDIS-STREAM-ADAPTER-ARE-NOT-COUNTED-ON-THE-METRICS-PORT
tags: [observability]
---

# Test plan

Use a mocked redis library (pattern of `tests/unit/observability/test_redis_stream_adapter.py`); no live Redis, no sleeps for the interval (pass a small or 0 interval, or patch the clock).

New `tests/unit/observability/stream/test_stream_publish_metrics.py`:
1. Redis unreachable, publish N, `flush()`: a registry holding the collector shows dropped = N, published = 0.
2. Redis healthy, publish N: published = N, dropped = 0.
3. No adapter yet, and the in-process and null adapters: both read 0, and the scrape creates no adapter.
4. A scrape calls no Redis command (the mock client's call count does not change).

In `tests/unit/observability/test_redis_stream_adapter.py`:
5. Long interval, 50 failed publishes: exactly one WARNING and no ERROR.
6. A stepped clock: the repeat line carries the number lost since the last line, the same whether the failures are connects or `xadd`s.
7. Recovery: the first line after it gives the total lost. Block the first failing `xadd` with an Event and overfill the queue meanwhile: those drops are in the total. Full-queue drops made before an earlier successful send are not.
8. Ping succeeds but every `xadd` fails, 50 events: the number of lines stays bounded and no recovery line appears. This is the case a ping-based recovery gets wrong.

9. In a subprocess: importing `src.engine.kernel` and `src.observability.stream` leaves `prometheus_client` out of `sys.modules`.
10. `tests/api/test_backend_metrics_port.py`: the internal port's text contains both names. Wiring: with an unreachable-Redis adapter as the factory's singleton (monkeypatched, restored after), publish N and flush; the manager's own registry shows dropped = N. Names with value 0 would pass with a wrong source.
11. Flapping: `xadd` fails and succeeds in turn, 50 times inside one interval: at most one offline and one recovery line, and the next offline line after the interval carries the losses in between.
12. One event that cannot be serialised, Redis healthy: dropped rises by 1, one line, no outage or recovery line.
13. `_connected` set False from outside right after a successful connect: the event is sent, or is counted with a line; never lost in silence.

Prove 5, 7 and 8 red first against the old adapter.

Scoped run: `tests/unit/observability/stream tests/unit/observability/test_redis_stream_adapter.py tests/unit/observability/test_event_stream_adapters.py tests/unit/observability/test_observability_hardening.py tests/integration/test_observatory_stream_outage.py tests/integration/observability/test_stream_backpressure.py tests/api/test_backend_metrics_port.py tests/unit/api/test_metrics_port.py tests/tools/test_perf_inventories_committed_in_sync.py`, `--basetemp` on /data. Ask rpg-planner-ubuntu before anything wider.
