"""A websocket client that falls behind is closed and its handler ends, not left short of a delta.

TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD: a dead body is sent as
removed once, so a dropped delta could leave it drawn for good; the stream closes the client
(1013) instead, its reconnect loads every living body again, and the handler ends, which removes
its tick listener."""
import asyncio
import time

from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from src.api.dependencies import get_engine_manager
from src.api.ws.stream import CLIENT_BEHIND, make_tick_enqueuer, router


def test_payloads_that_fit_are_queued_in_order():
    queue: asyncio.Queue = asyncio.Queue(maxsize=3)
    enqueue = make_tick_enqueuer(queue)
    for tick in (1, 2, 3):
        enqueue({"tick": tick})
    assert [queue.get_nowait()["tick"] for _ in range(3)] == [1, 2, 3]


def test_first_payload_that_does_not_fit_leaves_only_the_marker_and_later_ones_are_dropped():
    queue: asyncio.Queue = asyncio.Queue(maxsize=2)
    enqueue = make_tick_enqueuer(queue)
    for tick in range(1, 6):
        enqueue({"tick": tick})
    assert queue.qsize() == 1
    assert queue.get_nowait() is CLIENT_BEHIND
    enqueue({"tick": 6})
    assert queue.empty()


class _FakeManager:
    """Only what the /ws route uses: listeners, and the initial state."""

    def __init__(self) -> None:
        self.listeners = []

    def add_tick_listener(self, listener) -> None:
        self.listeners.append(listener)

    def remove_tick_listener(self, listener) -> None:
        self.listeners.remove(listener)

    def get_state(self):
        # Runs on the server loop after the listener is registered: 30 ticks arrive at once, so all
        # 30 enqueues run before the handler reads one, far more than its queue holds.
        for tick in range(1, 31):
            self.listeners[0]({"tick": tick, "changed": [], "removed": [], "events": []})
        return {"tick": 0, "world_time": 0, "entities_count": 0, "maturity": 0, "seed": 42}


def test_route_closes_a_client_that_falls_behind_and_removes_its_listener():
    manager = _FakeManager()
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_engine_manager] = lambda: manager
    with TestClient(app) as client, client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "handshake", "format": "json"})
        assert ws.receive_json()["seed"] == 42
        # No delta of the flood reaches the client: the queue holds only the marker, then the close.
        try:
            ws.receive_json()
            code = None
        except WebSocketDisconnect as closed:
            code = closed.code
        assert code == 1013
        # Checked while the client is still open (leaving it would cancel the handler anyway): the
        # handler ended on its own, without another tick, so its listener is gone.
        deadline = time.time() + 2.0
        while manager.listeners and time.time() < deadline:
            time.sleep(0.01)
        assert manager.listeners == []
