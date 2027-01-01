"""Published and lost events of the Redis stream adapter, as Prometheus counters read at scrape time.

The package `__init__` must not import this module: the engine loads no metrics library.
"""
from __future__ import annotations

from typing import Callable, Iterator, Optional

from prometheus_client.core import CounterMetricFamily, Metric

from src.observability.stream.adapters import RedisStreamAdapter
from src.observability.stream.base import EventStreamAdapter


class StreamPublishCollector:
    """Reads the counts the adapter already keeps. It creates no adapter and calls no Redis command."""

    def __init__(self, adapter_source: Callable[[], Optional[EventStreamAdapter]]) -> None:
        self._adapter_source = adapter_source

    def collect(self) -> Iterator[Metric]:
        """Both counters, 0 when there is no adapter yet or it is not the Redis one."""
        adapter = self._adapter_source()
        published = dropped = 0
        if isinstance(adapter, RedisStreamAdapter):
            published, dropped = adapter.published_count, adapter.dropped_count
        yield CounterMetricFamily("sim_stream_events_published", "Events the Redis stream adapter sent.", value=published)
        yield CounterMetricFamily(
            "sim_stream_events_dropped",
            "Events the Redis stream adapter lost (offline, publish error, full queue).",
            value=dropped,
        )
