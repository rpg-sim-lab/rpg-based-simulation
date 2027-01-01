from __future__ import annotations
import json
import logging
import collections
import threading
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from src.observability.events import SimulationEvent
from src.observability.stream.base import EventStreamAdapter

logger = logging.getLogger(__name__)


class NullEventStreamAdapter(EventStreamAdapter):
    """
    Event stream adapter that drops all events silently with zero overhead.
    Recommended for fast execution or test profiles with no observability requirements.
    """
    def __init__(self, **kwargs: Any) -> None:
        self.dropped_count = 0

    def publish(self, event: SimulationEvent) -> None:
        self.dropped_count += 1

    def publish_batch(self, events: List[SimulationEvent]) -> None:
        self.dropped_count += len(events)

    def health(self) -> Dict[str, Any]:
        return {
            "status": "healthy",
            "backend": "null",
            "dropped_events": self.dropped_count
        }

    def flush(self) -> None:
        pass

    def close(self) -> None:
        pass


class InProcessEventStreamAdapter(EventStreamAdapter):
    """
    Routes events in-process directly to the LiveEventPublisher broker.
    Maintains compatibility with Phase 5 WebSocket push infrastructure.
    """
    def __init__(self, **kwargs: Any) -> None:
        pass

    def publish(self, event: SimulationEvent) -> None:
        try:
            from src.observability.live.event_publisher import LiveEventPublisher
            LiveEventPublisher.get_instance().publish(event)
        except Exception as e:
            logger.error(f"InProcessEventStreamAdapter isolated publish error: {e}")

    def publish_batch(self, events: List[SimulationEvent]) -> None:
        for event in events:
            self.publish(event)

    def health(self) -> Dict[str, Any]:
        try:
            from src.observability.live.event_publisher import LiveEventPublisher
            pub = LiveEventPublisher.get_instance()
            return {
                "status": "healthy",
                "backend": "in_process",
                "total_published": pub.total_published,
                "total_dropped": pub.total_dropped,
                "active_subscribers": len(pub.subscribers)
            }
        except Exception as e:
            return {
                "status": "degraded",
                "backend": "in_process",
                "error": str(e)
            }

    def flush(self) -> None:
        pass

    def close(self) -> None:
        pass


class RedisStreamAdapter(EventStreamAdapter):
    """
    Adapter that publishes events directly to an external Redis Stream (xadd).
    Features high-resilience safety, allowing the simulation to proceed normally
    without crashing if the Redis server is unreachable or the dependency is missing.
    Uses an internal thread-safe queue and a background daemon publisher thread
    to ensure non-blocking execution of the simulation tick loop.
    """
    def __init__(
        self,
        redis_url: str = "redis://localhost:6379/0",
        stream_name: str = "simulation:events",
        max_queue_size: int = 1000,
        offline_warning_interval_s: float = 60.0,
        **kwargs: Any
    ) -> None:
        self.redis_url = redis_url
        self.stream_name = stream_name
        self.max_queue_size = max_queue_size
        self.client = None
        self._connected = False
        self.dropped_count = 0
        self.published_count = 0
        self.last_error: Optional[str] = None
        self.last_success_at: Optional[str] = None
        self.backpressure_active = False

        # Thread-safe queue
        self._queue = collections.deque()
        self._queue_lock = threading.Lock()
        self._queue_cond = threading.Condition(self._queue_lock)
        # Count of events popped from _queue but not yet fully processed by
        # _send_to_redis() (TCK-20260915-REDIS-ADAPTER-FLUSH-PUBLISHED-COUNTER-RACE) --
        # flush() must wait for this to reach 0 too, not just for _queue to empty.
        self._in_flight = 0

        self._running = True
        self._worker_thread = None

        # Outage log state, touched only here and by the worker thread. An outage opens at a failed
        # connect or xadd and closes at the next successful xadd.
        self.offline_warning_interval_s = offline_warning_interval_s
        self._outage_started_at: Optional[float] = None
        self._outage_has_line = False
        self._dropped_at_last_success = 0
        self._unreported_lost = 0  # lost in closed outages that no recovery line has named
        self._lost_in_lines = 0    # how much of the unreported and current loss a line has named
        self._last_offline_warning_at: Optional[float] = None
        self._last_payload_warning_at: Optional[float] = None

        # Initial connect check (safe); it counts no lost event
        if self._connect() is None:
            self._note_outage_failure()

        # Start worker thread
        self._worker_thread = threading.Thread(
            target=self._publish_worker,
            name="RedisStreamPublisherWorker",
            daemon=True
        )
        self._worker_thread.start()

    def _connect(self) -> Optional[Any]:
        """Return a client that answered a ping, or None with the cause in `last_error`. Logs nothing."""
        try:
            import redis
            client = redis.from_url(
                self.redis_url,
                socket_connect_timeout=1.0,
                socket_timeout=1.0,
                decode_responses=True
            )
            self.client = client
            # Safe connection ping verification
            client.ping()
            self._connected = True
            self.last_success_at = datetime.now(timezone.utc).isoformat()
            self.last_error = None
            return client
        except ImportError:
            self.last_error = "redis package not installed"
        except Exception as e:
            self.last_error = f"Connection failed: {e}"
        self._connected = False
        return None

    def _count_dropped(self) -> None:
        with self._queue_lock:
            self.dropped_count += 1

    def _warning_due(self, last_at: Optional[float], now: float) -> bool:
        return last_at is None or now - last_at >= self.offline_warning_interval_s

    def _note_outage_failure(self) -> None:
        """Open an outage if none is open, and write at most one warning per interval. Count the event first."""
        now = time.monotonic()
        if self._outage_started_at is None:
            self._outage_started_at = now
        if not self._warning_due(self._last_offline_warning_at, now):
            return
        in_outage = self.dropped_count - self._dropped_at_last_success
        pending = self._unreported_lost + in_outage
        logger.warning(
            "Redis offline or unreachable: %s. RedisStreamAdapter running in degraded mode; "
            "events: %d lost since the last line, %d in this outage.",
            self.last_error, pending - self._lost_in_lines, in_outage)
        self._lost_in_lines = pending
        self._last_offline_warning_at = now
        self._outage_has_line = True

    def _note_success(self) -> None:
        """Close an open outage. Called after a successful xadd, not after a successful ping."""
        dropped = self.dropped_count  # read once: publish() on another thread can add to it
        if self._outage_started_at is not None:
            lost = self._unreported_lost + dropped - self._dropped_at_last_success
            if self._outage_has_line:
                logger.warning(
                    "Redis reachable again after %.0f s: %d events lost and not replayed.",
                    time.monotonic() - self._outage_started_at, lost)
                lost = 0
                self._lost_in_lines = 0
            self._unreported_lost = lost
            self._outage_started_at = None
            self._outage_has_line = False
        self._dropped_at_last_success = dropped

    def _publish_worker(self) -> None:
        while self._running:
            event = None
            with self._queue_lock:
                while len(self._queue) == 0 and self._running:
                    self._queue_cond.wait(timeout=0.1)
                if not self._running:
                    break
                if len(self._queue) > 0:
                    event = self._queue.popleft()
                    self._in_flight += 1

            if event:
                try:
                    self._send_to_redis(event)
                finally:
                    # Always decrement, even if _send_to_redis() somehow raised despite its own
                    # internal try/except -- flush() must never hang on a stuck counter.
                    with self._queue_lock:
                        self._in_flight -= 1

    def _send_to_redis(self, event: SimulationEvent) -> None:
        try:
            payload = {
                "event_type": event.event_type,
                "event_category": event.event_category,
                "severity": event.severity,
                "tick": str(event.tick),
                "message": event.message,
                "payload": event.model_dump_json()
            }
        except (ArithmeticError, AttributeError, LookupError, RuntimeError, TypeError, ValueError) as e:
            # pydantic's serialisation error is a ValueError, RecursionError a RuntimeError. The worker has no handler of its own.
            # A broken event is not an outage.
            self._count_dropped()
            self.last_error = f"Publish failed: {e}"
            now = time.monotonic()
            if self._warning_due(self._last_payload_warning_at, now):
                logger.warning("RedisStreamAdapter dropped an event it cannot serialise: %s", e)
                self._last_payload_warning_at = now
            return

        # A local reference: health() on another thread may clear _connected at any time.
        client = self.client if self._connected else None
        if client is None:
            client = self._connect()
        if client is None:
            self._count_dropped()
            self._note_outage_failure()
            return

        try:
            # Limit the stream size (approximate capping)
            client.xadd(self.stream_name, payload, maxlen=self.max_queue_size, approximate=True)
        except Exception as e:
            self._count_dropped()
            self.last_error = f"Publish failed: {e}"
            self._connected = False
            self._note_outage_failure()
            return

        self.published_count += 1
        self.last_success_at = datetime.now(timezone.utc).isoformat()
        self.last_error = None
        self._note_success()

    def publish(self, event: SimulationEvent) -> None:
        if self.max_queue_size <= 0:
            self._count_dropped()
            self.backpressure_active = True
            return

        with self._queue_lock:
            if len(self._queue) >= self.max_queue_size:
                # Queue is full, apply backpressure policy
                if event.severity in ("DEBUG", "INFO"):
                    self.dropped_count += 1
                    self.backpressure_active = True
                    return
                else:
                    # It's high severity (WARNING/ERROR/CRITICAL). Find a lower severity event to evict.
                    evicted = False
                    temp_list = list(self._queue)
                    for idx, item in enumerate(temp_list):
                        if item.severity in ("DEBUG", "INFO"):
                            del temp_list[idx]
                            evicted = True
                            self.dropped_count += 1
                            self.backpressure_active = True
                            break
                    if evicted:
                        self._queue = collections.deque(temp_list)
                    else:
                        # No low-severity event to evict, we must drop this high-severity event too
                        self.dropped_count += 1
                        self.backpressure_active = True
                        return

            self._queue.append(event)
            self._queue_cond.notify()

    def publish_batch(self, events: List[SimulationEvent]) -> None:
        for event in events:
            self.publish(event)

    def health(self) -> Dict[str, Any]:
        # Validate dynamic ping status
        if self._connected and self.client:
            try:
                self.client.ping()
            except Exception as e:
                self._connected = False
                self.last_error = f"Ping failed: {e}"

        with self._queue_lock:
            q_size = len(self._queue)

        return {
            "status": "healthy" if self._connected else "degraded",
            "backend": "redis",
            "connected": self._connected,
            "queue_size": q_size,
            "max_queue_size": self.max_queue_size,
            "published_events": self.published_count,
            "dropped_events": self.dropped_count,
            "backpressure_active": self.backpressure_active,
            "last_publish_error": self.last_error,
            "last_success_at": self.last_success_at
        }

    def flush(self) -> None:
        """Block until every event queued before this call has been fully processed: sent to
        Redis (or dropped, whichever applies) AND its bookkeeping (published_count/dropped_count/
        health state) updated -- not merely dequeued.

        The worker thread pops an event off the internal queue (making it empty) before it calls
        _send_to_redis(), which is where the actual xadd() call and counter updates happen. A
        caller relying on "queue empty" alone would see a window where the event has left the
        queue but its counters have not yet been updated
        (TCK-20260915-REDIS-ADAPTER-FLUSH-PUBLISHED-COUNTER-RACE) -- waiting on `_in_flight` too
        closes that window.
        """
        start_time = time.perf_counter()
        while time.perf_counter() - start_time < 5.0:  # 5s max wait
            with self._queue_lock:
                if len(self._queue) == 0 and self._in_flight == 0:
                    break
            time.sleep(0.01)

    def close(self) -> None:
        self._running = False
        with self._queue_lock:
            self._queue_cond.notify_all()
        if self._worker_thread:
            self._worker_thread.join(timeout=1.0)
        if self.client:
            try:
                self.client.close()
            except Exception:
                pass
            self.client = None
            self._connected = False
