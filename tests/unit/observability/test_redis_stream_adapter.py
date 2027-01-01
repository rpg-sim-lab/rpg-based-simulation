from __future__ import annotations
import sys
import threading
import time
import pytest
from unittest.mock import MagicMock, patch
from src.observability.events import SimulationEvent
from src.observability.stream.adapters import RedisStreamAdapter


def make_mock_event(severity: str = "INFO", message: str = "test message") -> SimulationEvent:
    return SimulationEvent(
        event_type="test",
        event_category="movement",
        severity=severity,
        source_system="test_system",
        message=message,
        tick=1
    )


def test_redis_adapter_async_non_blocking():
    """Verify that event publishing is asynchronous, returns immediately, and eventually publishes to Redis."""
    mock_client = MagicMock()
    mock_client.ping.return_value = True
    
    mock_redis = MagicMock()
    mock_redis.from_url.return_value = mock_client
    
    with patch.dict("sys.modules", {"redis": mock_redis}):
        adapter = RedisStreamAdapter(
            redis_url="redis://localhost:6379/0",
            stream_name="test:events",
            max_queue_size=10
        )
        
        event = make_mock_event(severity="INFO", message="Async testing")
        
        # Publish should return immediately
        adapter.publish(event)
        
        # Wait a short duration for the background thread to pick up the event and publish it
        adapter.flush()
        
        assert mock_client.xadd.call_count == 1
        call_args = mock_client.xadd.call_args[0]
        assert call_args[0] == "test:events"
        payload = call_args[1]
        assert payload["severity"] == "INFO"
        assert payload["message"] == "Async testing"
        
        # Check health metrics
        health = adapter.health()
        assert health["status"] == "healthy"
        assert health["published_events"] == 1
        assert health["dropped_events"] == 0
        assert health["queue_size"] == 0
        
        adapter.close()


def test_redis_adapter_backpressure_eviction_and_dropping():
    """Verify that backpressure selectively drops DEBUG/INFO and prioritizes high-severity events."""
    mock_client = MagicMock()
    mock_client.ping.return_value = True
    
    # We will block the background worker from completing or just not start a fast publisher thread.
    # To easily simulate a full queue, we can temporarily disable the worker thread from consuming
    # or just configure the adapter queue capacity very low (e.g. max_queue_size = 3).
    mock_redis = MagicMock()
    mock_redis.from_url.return_value = mock_client
    
    with patch.dict("sys.modules", {"redis": mock_redis}):
        adapter = RedisStreamAdapter(
            redis_url="redis://localhost:6379/0",
            stream_name="test:events",
            max_queue_size=3
        )
        
        # Stop background worker immediately to keep items in queue
        adapter._running = False
        adapter._queue_cond.acquire()
        adapter._queue_cond.notify_all()
        adapter._queue_cond.release()
        if adapter._worker_thread:
            adapter._worker_thread.join(timeout=1.0)
        
        # Now enqueue 3 low-severity events
        ev_info1 = make_mock_event(severity="INFO", message="info 1")
        ev_info2 = make_mock_event(severity="DEBUG", message="debug 2")
        ev_info3 = make_mock_event(severity="INFO", message="info 3")
        
        adapter.publish(ev_info1)
        adapter.publish(ev_info2)
        adapter.publish(ev_info3)
        
        assert len(adapter._queue) == 3
        assert adapter.dropped_count == 0
        
        # 4. Enqueue a fourth low-severity event. It should be dropped immediately.
        ev_info4 = make_mock_event(severity="INFO", message="info 4")
        adapter.publish(ev_info4)
        
        assert len(adapter._queue) == 3
        assert adapter.dropped_count == 1
        assert adapter.backpressure_active is True
        
        # 5. Enqueue a high-severity event (WARNING). It should evict a low-severity event (e.g. ev_info1)
        ev_warn = make_mock_event(severity="WARNING", message="warn high")
        adapter.publish(ev_warn)
        
        # Queue should still be at capacity
        assert len(adapter._queue) == 3
        assert adapter.dropped_count == 2  # Incremented due to eviction
        
        # Verify that WARNING is in the queue, and ev_info1 (the first low severity item found) was removed
        queue_messages = [item.message for item in adapter._queue]
        assert "warn high" in queue_messages
        assert "info 1" not in queue_messages
        
        # 6. If the queue is saturated with only high-severity events, a new high-severity event should be dropped.
        # Clear the queue first
        adapter._queue.clear()
        adapter.dropped_count = 0
        
        ev_err1 = make_mock_event(severity="ERROR", message="err 1")
        ev_crit2 = make_mock_event(severity="CRITICAL", message="crit 2")
        ev_warn3 = make_mock_event(severity="WARNING", message="warn 3")
        
        adapter.publish(ev_err1)
        adapter.publish(ev_crit2)
        adapter.publish(ev_warn3)
        
        assert len(adapter._queue) == 3
        
        # Publish an ERROR event. No low-severity items exist, so it should be dropped.
        ev_err4 = make_mock_event(severity="ERROR", message="err 4")
        adapter.publish(ev_err4)
        
        assert len(adapter._queue) == 3
        assert adapter.dropped_count == 1
        assert "err 4" not in [item.message for item in adapter._queue]
        
        adapter.close()


def test_redis_adapter_degraded_fallback():
    """Verify that RedisStreamAdapter remains degraded but safe when connection ping fails."""
    mock_client = MagicMock()
    mock_client.ping.side_effect = Exception("Redis unreachable")
    
    mock_redis = MagicMock()
    mock_redis.from_url.return_value = mock_client
    
    with patch.dict("sys.modules", {"redis": mock_redis}):
        adapter = RedisStreamAdapter(
            redis_url="redis://invalid-host:6379/0",
            stream_name="test:events",
            max_queue_size=5
        )
        
        health = adapter.health()
        assert health["status"] == "degraded"
        assert health["connected"] is False
        assert "Connection failed" in health["last_publish_error"]
        
        # Enqueuing should drop the event gracefully rather than blocking or throwing
        adapter.publish(make_mock_event())
        adapter.flush()
        assert adapter.dropped_count == 1

        adapter.close()


def test_flush_waits_for_send_to_redis_to_complete_not_just_queue_drain():
    """TCK-20260915-REDIS-ADAPTER-FLUSH-PUBLISHED-COUNTER-RACE: flush()'s old contract was only
    "the queue is empty", not "every dequeued event has finished processing". The worker thread
    pops an event (queue empties) and releases the lock *before* calling _send_to_redis(), which is
    where the xadd() call and published_count update happen -- so flush() could return in the gap
    between those two steps. Reproduced this on CI (mock_client.xadd.call_count == 1 passed while
    health()["published_events"] == 1 failed as 0), which never reproduced locally because the gap
    is normally sub-millisecond. This test forces the gap open deterministically via a real delay
    inside the mocked xadd(), rather than relying on scheduler timing luck to catch the race."""
    mock_client = MagicMock()
    mock_client.ping.return_value = True

    def slow_xadd(*args, **kwargs):
        time.sleep(0.05)

    mock_client.xadd.side_effect = slow_xadd

    mock_redis = MagicMock()
    mock_redis.from_url.return_value = mock_client

    with patch.dict("sys.modules", {"redis": mock_redis}):
        adapter = RedisStreamAdapter(
            redis_url="redis://localhost:6379/0",
            stream_name="test:events",
            max_queue_size=10
        )

        adapter.publish(make_mock_event(severity="INFO", message="Slow publish"))
        adapter.flush()

        # Pre-fix, flush() could return before the 50ms slow_xadd() call (and the
        # published_count increment right after it) had run -- this assertion is the exact
        # shape of the CI failure, forced open deterministically rather than by luck.
        health = adapter.health()
        assert health["published_events"] == 1
        assert mock_client.xadd.call_count == 1

        adapter.close()


def test_flush_also_waits_for_dropped_count_bookkeeping():
    """Same race, the disconnected-client/dropped path: _send_to_redis() increments
    dropped_count (not published_count) in that branch, at the identical point outside the lock,
    so it is exposed to the same flush()-races-ahead-of-bookkeeping window."""
    mock_client = MagicMock()
    mock_client.ping.side_effect = Exception("Redis unreachable")

    mock_redis = MagicMock()
    mock_redis.from_url.return_value = mock_client

    with patch.dict("sys.modules", {"redis": mock_redis}):
        adapter = RedisStreamAdapter(
            redis_url="redis://invalid-host:6379/0",
            stream_name="test:events",
            max_queue_size=5
        )

        # Slow down the reconnect-check path (_send_to_redis calls _connect() again when not
        # connected) so the drop's bookkeeping update is delayed the same way slow_xadd delays
        # the published-path update above.
        original_connect = adapter._connect

        def slow_connect():
            time.sleep(0.05)
            original_connect()

        adapter._connect = slow_connect

        adapter.publish(make_mock_event())
        adapter.flush()

        assert adapter.dropped_count == 1

        adapter.close()


# --- outage logging (TCK-20261224-EVENTS-LOST-BY-THE-REDIS-STREAM-ADAPTER-ARE-NOT-COUNTED-ON-THE-METRICS-PORT) ---

ADAPTER_LOGGER = "src.observability.stream.adapters"


def _mock_redis(ping_error=None, xadd_side_effect=None):
    client = MagicMock()
    client.ping.return_value = True
    if ping_error is not None:
        client.ping.side_effect = ping_error
    if xadd_side_effect is not None:
        client.xadd.side_effect = xadd_side_effect
    module = MagicMock()
    module.from_url.return_value = client
    return module, client


class _SteppedClock:
    """Stands in for the adapter's `time` module: monotonic() moves only when the test says so."""

    def __init__(self):
        self.now = 1000.0
        self.perf_counter = time.perf_counter
        self.sleep = time.sleep

    def monotonic(self):
        return self.now


def _adapter_lines(caplog):
    return [(r.levelname, r.getMessage()) for r in caplog.records if r.name == ADAPTER_LOGGER]


def _publish_and_flush(adapter, count):
    for _ in range(count):
        adapter.publish(make_mock_event())
    adapter.flush()


def test_a_long_outage_writes_one_warning_and_no_error(caplog):
    module, _ = _mock_redis(ping_error=Exception("Redis unreachable"))
    with patch.dict("sys.modules", {"redis": module}), caplog.at_level("INFO", logger=ADAPTER_LOGGER):
        adapter = RedisStreamAdapter(max_queue_size=100, offline_warning_interval_s=3600.0)
        _publish_and_flush(adapter, 50)
        adapter.close()

    assert adapter.dropped_count == 50
    assert [level for level, _ in _adapter_lines(caplog)] == ["WARNING"]


@pytest.mark.parametrize("failing", ["connect", "xadd"])
def test_the_repeat_line_carries_the_number_lost_since_the_last_line(caplog, monkeypatch, failing):
    error = Exception("Redis unreachable")
    module, _ = _mock_redis(ping_error=error if failing == "connect" else None,
                            xadd_side_effect=error if failing == "xadd" else None)
    clock = _SteppedClock()
    monkeypatch.setattr("src.observability.stream.adapters.time", clock)
    with patch.dict("sys.modules", {"redis": module}), caplog.at_level("INFO", logger=ADAPTER_LOGGER):
        adapter = RedisStreamAdapter(max_queue_size=100, offline_warning_interval_s=60.0)
        _publish_and_flush(adapter, 5)
        clock.now += 61.0
        _publish_and_flush(adapter, 3)
        adapter.close()

    messages = [message for _, message in _adapter_lines(caplog)]
    assert len(messages) == 2, messages
    # The first line opens at the connect in __init__ (nothing lost yet) or at the first failed xadd (1 lost).
    first_lost = 0 if failing == "connect" else 1
    assert f"{first_lost} lost since the last line" in messages[0]
    assert f"{6 - first_lost} lost since the last line, 6 in this outage" in messages[1]


def test_the_recovery_line_gives_the_total_lost(caplog):
    entered, release = threading.Event(), threading.Event()
    calls = []

    def xadd(*args, **kwargs):
        calls.append(1)
        if len(calls) == 2:
            entered.set()
            release.wait(5.0)
            raise Exception("connection reset")

    module, _ = _mock_redis(xadd_side_effect=xadd)
    with patch.dict("sys.modules", {"redis": module}), caplog.at_level("INFO", logger=ADAPTER_LOGGER):
        adapter = RedisStreamAdapter(max_queue_size=2, offline_warning_interval_s=3600.0)
        _publish_and_flush(adapter, 1)
        adapter.publish(make_mock_event())  # blocks inside xadd
        assert entered.wait(5.0)
        for _ in range(5):  # two are queued, three do not fit
            adapter.publish(make_mock_event())
        release.set()
        adapter.flush()
        adapter.close()

    messages = [message for _, message in _adapter_lines(caplog)]
    assert len(messages) == 2, messages
    assert "reachable again" in messages[1] and "4 events lost" in messages[1], messages[1]


def test_drops_before_an_earlier_successful_send_are_not_in_the_outage_total(caplog):
    fail = []

    def xadd(*args, **kwargs):
        if fail:
            fail.pop()
            raise Exception("connection reset")

    module, _ = _mock_redis(xadd_side_effect=xadd)
    with patch.dict("sys.modules", {"redis": module}), caplog.at_level("INFO", logger=ADAPTER_LOGGER):
        adapter = RedisStreamAdapter(max_queue_size=10, offline_warning_interval_s=3600.0)
        adapter.dropped_count = 7  # full-queue drops made while Redis was healthy
        _publish_and_flush(adapter, 1)
        fail.append(1)
        _publish_and_flush(adapter, 2)
        adapter.close()

    messages = [message for _, message in _adapter_lines(caplog)]
    assert "1 events lost" in messages[-1], messages


def test_a_ping_that_works_while_every_write_fails_stays_bounded(caplog):
    module, _ = _mock_redis(xadd_side_effect=Exception("OOM command not allowed"))
    with patch.dict("sys.modules", {"redis": module}), caplog.at_level("INFO", logger=ADAPTER_LOGGER):
        adapter = RedisStreamAdapter(max_queue_size=100, offline_warning_interval_s=3600.0)
        _publish_and_flush(adapter, 50)
        adapter.close()

    lines = _adapter_lines(caplog)
    assert len(lines) == 1, lines
    assert "reachable again" not in lines[0][1]


def test_a_flapping_connection_writes_one_outage_and_one_recovery_line(caplog, monkeypatch):
    calls = []

    def xadd(*args, **kwargs):
        calls.append(1)
        if len(calls) % 2 == 1:
            raise Exception("connection reset")

    module, client = _mock_redis(xadd_side_effect=xadd)
    clock = _SteppedClock()
    monkeypatch.setattr("src.observability.stream.adapters.time", clock)
    with patch.dict("sys.modules", {"redis": module}), caplog.at_level("INFO", logger=ADAPTER_LOGGER):
        adapter = RedisStreamAdapter(max_queue_size=200, offline_warning_interval_s=60.0)
        _publish_and_flush(adapter, 100)  # 50 failures, each followed by a success
        assert len(_adapter_lines(caplog)) == 2, _adapter_lines(caplog)
        clock.now += 61.0
        _publish_and_flush(adapter, 1)
        adapter.close()

    messages = [message for _, message in _adapter_lines(caplog)]
    assert len(messages) == 3, messages
    assert "50 lost since the last line" in messages[2], messages[2]  # 49 silent outages and this one


def test_an_event_that_cannot_be_serialised_is_not_an_outage(caplog):
    module, client = _mock_redis()
    broken = make_mock_event()
    object.__setattr__(broken, "payload", {"bad": object()})
    with patch.dict("sys.modules", {"redis": module}), caplog.at_level("INFO", logger=ADAPTER_LOGGER):
        adapter = RedisStreamAdapter(max_queue_size=10)
        adapter.publish(broken)
        adapter.flush()
        adapter.publish(make_mock_event())
        adapter.flush()
        adapter.close()

    assert adapter.dropped_count == 1
    assert client.xadd.call_count == 1
    lines = _adapter_lines(caplog)
    assert len(lines) == 1 and "serialis" in lines[0][1], lines


def test_a_connected_flag_cleared_from_outside_does_not_lose_the_event_in_silence():
    module, client = _mock_redis(ping_error=Exception("Redis unreachable"))
    with patch.dict("sys.modules", {"redis": module}):
        adapter = RedisStreamAdapter(max_queue_size=10)
        client.ping.side_effect = None
        connect = adapter._connect

        def connect_then_lose_the_flag():
            connected = connect()
            adapter._connected = False  # what health() on another thread does
            return connected

        adapter._connect = connect_then_lose_the_flag
        adapter.publish(make_mock_event())
        adapter.flush()
        adapter.close()

    assert client.xadd.call_count == 1
    assert adapter.published_count == 1
    assert adapter.dropped_count == 0


def test_an_unexpected_serialisation_error_does_not_end_the_publisher_thread(monkeypatch):
    def explode(self, *args, **kwargs):
        raise RuntimeError("serialiser broke")

    module, client = _mock_redis()
    with patch.dict("sys.modules", {"redis": module}):
        adapter = RedisStreamAdapter(max_queue_size=10)
        with monkeypatch.context() as broken:
            broken.setattr(SimulationEvent, "model_dump_json", explode)
            adapter.publish(make_mock_event())
            adapter.flush()
        adapter.publish(make_mock_event())
        adapter.flush()
        alive = adapter._worker_thread.is_alive()
        adapter.close()

    assert alive
    assert (adapter.dropped_count, adapter.published_count) == (1, 1)
    assert client.xadd.call_count == 1
