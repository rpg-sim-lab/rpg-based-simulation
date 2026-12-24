"""A websocket client that falls behind is closed, not silently short of a delta.

TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD: a dead body is sent as
removed once, so a dropped delta could leave it drawn for good; the stream closes the client
instead, and its reconnect loads every living body again."""
import asyncio

from src.api.ws.stream import make_tick_enqueuer


def test_payloads_that_fit_are_queued_in_order():
    queue: asyncio.Queue = asyncio.Queue(maxsize=3)
    overflows = []
    enqueue = make_tick_enqueuer(queue, lambda: overflows.append(1))
    for tick in (1, 2, 3):
        enqueue({"tick": tick})
    assert [queue.get_nowait()["tick"] for _ in range(3)] == [1, 2, 3]
    assert overflows == []


def test_first_payload_that_does_not_fit_calls_on_overflow_once_and_later_ones_are_dropped():
    queue: asyncio.Queue = asyncio.Queue(maxsize=2)
    overflows = []
    enqueue = make_tick_enqueuer(queue, lambda: overflows.append(1))
    for tick in range(1, 6):
        enqueue({"tick": tick})
    assert overflows == [1]
    # Room again after a read does not resume the stream: the client is being closed.
    queue.get_nowait()
    enqueue({"tick": 6})
    assert queue.qsize() == 1
    assert overflows == [1]
