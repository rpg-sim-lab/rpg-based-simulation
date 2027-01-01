"""The stream publish counters on a metrics registry, with a mocked redis library."""
from __future__ import annotations

import subprocess
import sys
from unittest.mock import MagicMock, patch

import pytest
from prometheus_client import CollectorRegistry

from src.observability.events import SimulationEvent
from src.observability.stream import factory
from src.observability.stream.adapters import InProcessEventStreamAdapter, NullEventStreamAdapter, RedisStreamAdapter
from src.observability.stream.publish_metrics import StreamPublishCollector

PUBLISHED = "sim_stream_events_published_total"
DROPPED = "sim_stream_events_dropped_total"


def _event() -> SimulationEvent:
    return SimulationEvent(event_type="test", event_category="movement", severity="INFO",
                           source_system="test_system", message="m", tick=1)


def _registry(source) -> CollectorRegistry:
    registry = CollectorRegistry()
    registry.register(StreamPublishCollector(source))
    return registry


def _mock_redis(ping_error=None):
    client = MagicMock()
    client.ping.return_value = True
    if ping_error is not None:
        client.ping.side_effect = ping_error
    module = MagicMock()
    module.from_url.return_value = client
    return module, client


@pytest.mark.parametrize("ping_error,published,dropped", [(Exception("unreachable"), 0.0, 7.0), (None, 7.0, 0.0)])
def test_the_registry_shows_what_the_adapter_sent_and_lost(ping_error, published, dropped):
    module, _ = _mock_redis(ping_error)
    with patch.dict("sys.modules", {"redis": module}):
        adapter = RedisStreamAdapter(max_queue_size=10)
        for _ in range(7):
            adapter.publish(_event())
        adapter.flush()
        adapter.close()
    registry = _registry(lambda: adapter)

    assert registry.get_sample_value(PUBLISHED) == published
    assert registry.get_sample_value(DROPPED) == dropped


@pytest.mark.parametrize("adapter", [None, InProcessEventStreamAdapter(), NullEventStreamAdapter()])
def test_without_a_redis_adapter_both_read_zero(adapter):
    if isinstance(adapter, NullEventStreamAdapter):
        adapter.publish(_event())  # its own drop count is not a loss
    registry = _registry(lambda: adapter)

    assert registry.get_sample_value(PUBLISHED) == 0.0
    assert registry.get_sample_value(DROPPED) == 0.0


def test_a_scrape_creates_no_adapter(monkeypatch):
    monkeypatch.setattr(factory, "_adapter", None)
    registry = _registry(factory.peek_event_stream_adapter)

    assert registry.get_sample_value(DROPPED) == 0.0
    assert factory._adapter is None


def test_a_scrape_calls_no_redis_command():
    module, client = _mock_redis()
    with patch.dict("sys.modules", {"redis": module}):
        adapter = RedisStreamAdapter(max_queue_size=10)
        before = len(client.method_calls)
        _registry(lambda: adapter).get_sample_value(DROPPED)
        assert len(client.method_calls) == before
        adapter.close()


def test_the_engine_and_the_stream_package_load_no_metrics_library():
    code = ("import sys, src.engine.kernel, src.observability.stream; "
            "sys.exit(1 if 'prometheus_client' in sys.modules else 0)")

    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120)

    assert result.returncode == 0, result.stderr
