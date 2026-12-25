"""
Unit tests for V2EngineManager's engine-liveness accessors and health computation
(TCK-20260817-ENGINE-LIVENESS-HEALTH-EPIC), plus total_spawned/total_deaths counters
(TCK-20260821-REST-MAP-STATIC-STATS).

Covers:
- `is_thread_alive` reflecting the real background thread's lifecycle.
- `get_health_status()`'s three states: unhealthy (dead thread), degraded (stale tick while
  alive and not paused), ok (healthy, or paused-but-stale which must NOT be degraded).
- `total_spawned` incremented once per tick via a new-ids set-diff on `state.entities.keys()`;
  `total_deaths` counting each body once, when first seen dead (TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES);
  both zeroed by `reset()`.
- the after-tick step settling a chronicle death row's late cause from the body's death record.
"""
import dataclasses
import time
from unittest.mock import patch

from src.api.engine_manager import V2EngineManager
from src.config.profiles import PROD_DEFAULT
from src.core.builder import V2EntityBuilder
from src.engine.kernel import Kernel
from src.observability.events import SimulationEvent


def _poll_until(predicate, timeout=2.0, interval=0.01):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return predicate()


def test_is_thread_alive_reflects_real_thread_state():
    manager = V2EngineManager(PROD_DEFAULT, seed=42)
    try:
        assert manager.is_thread_alive is False
        manager.start()
        assert manager.is_thread_alive is True
    finally:
        manager.stop()
    assert manager.is_thread_alive is False


def test_last_tick_age_seconds_uses_tick_times_then_started_at_fallback():
    manager = V2EngineManager(PROD_DEFAULT, seed=42)
    try:
        assert manager.last_tick_age_seconds is None

        manager.start()
        # Before the first tick completes, falls back to started_at.
        assert manager.last_tick_age_seconds is not None

        assert _poll_until(lambda: len(manager._tick_times) > 0)
        age_from_tick = manager.last_tick_age_seconds
        assert age_from_tick is not None
        assert age_from_tick < 2.0
    finally:
        manager.stop()


def test_get_health_status_killed_thread_reports_unhealthy_synthetic():
    manager = V2EngineManager(PROD_DEFAULT, seed=42)
    real_thread = None
    try:
        manager.start()
        assert _poll_until(lambda: len(manager._tick_times) > 0)
        real_thread = manager._thread

        class _DeadThread:
            def is_alive(self):
                return False

        manager._thread = _DeadThread()
        status = manager.get_health_status()
        assert status["status"] == "unhealthy"
        assert status["engine"]["thread_alive"] is False
    finally:
        manager._thread = real_thread
        manager.stop()


def test_get_health_status_killed_thread_reports_unhealthy_realistic():
    manager = V2EngineManager(PROD_DEFAULT, seed=42)
    try:
        manager.start()
        assert _poll_until(lambda: len(manager._tick_times) > 0)

        # Kernel uses __slots__, so tick_once must be patched at the class level,
        # not reassigned on the instance.
        with patch.object(Kernel, "tick_once", side_effect=RuntimeError("simulated kernel failure")):
            assert _poll_until(lambda: not manager._thread.is_alive())
            status = manager.get_health_status()
            assert status["status"] == "unhealthy"
            assert manager.errors_total >= 1
    finally:
        manager.stop()


def test_get_health_status_stale_tick_reports_degraded():
    manager = V2EngineManager(PROD_DEFAULT, seed=42)
    try:
        manager.start()
        assert _poll_until(lambda: len(manager._tick_times) > 0)

        with manager._state_lock:
            manager._tick_times.append(time.time() - 10.0)

        status = manager.get_health_status()
        assert status["status"] == "degraded"
        assert status["engine"]["thread_alive"] is True
        assert status["engine"]["paused"] is False
    finally:
        manager.stop()


def test_get_health_status_paused_stays_ok():
    manager = V2EngineManager(PROD_DEFAULT, seed=42)
    try:
        manager.start()
        assert _poll_until(lambda: len(manager._tick_times) > 0)
        manager.pause()

        with manager._state_lock:
            manager._tick_times.append(time.time() - 10.0)

        status = manager.get_health_status()
        assert status["status"] == "ok"
        assert status["engine"]["paused"] is True
    finally:
        manager.stop()


def _make_entity(eid: int):
    return (
        V2EntityBuilder(eid)
        .kind("goblin")
        .location(0.0, 0.0)
        .combat(hp=10, max_hp=10, atk=1, def_stat=1, attack_range=1, alive=True, readiness=100.0)
        .inventory(gold=0)
        .build()
    )


def test_engine_manager_total_spawned_incremented_on_new_entity():
    """Kernel.tick_once must be patched at the class level, not the instance -- Kernel uses
    __slots__ (see test_get_health_status_killed_thread_reports_unhealthy_realistic above)."""
    manager = V2EngineManager(PROD_DEFAULT, seed=42)
    spawned = {"done": False}

    def _side_effect():
        old = manager._kernel._state
        if not spawned["done"]:
            spawned["done"] = True
            entities = dict(old.entities)
            entities[999901] = _make_entity(999901)
            manager._kernel._state = dataclasses.replace(old, entities=entities, tick=old.tick + 1)
        else:
            manager._kernel._state = dataclasses.replace(old, tick=old.tick + 1)

    try:
        with patch.object(Kernel, "tick_once", side_effect=_side_effect):
            manager.start()
            assert _poll_until(lambda: manager.total_spawned >= 1)
            assert manager.total_spawned == 1
            assert manager.total_deaths == 0
    finally:
        manager.stop()


def _kill_in_place(entity):
    return dataclasses.replace(entity, combat=dataclasses.replace(entity.combat, alive=False))


def _living_id(state):
    return next(eid for eid, ent in sorted(state.entities.items()) if getattr(ent, "combat", None) is not None and ent.combat.alive)


def _run_steps(manager, steps):
    """Patch tick_once with ``steps`` (each takes the old state, returns the new one), run them, then stop."""
    calls = {"n": 0}

    def _side_effect():
        old = manager._kernel._state
        step = steps[calls["n"]] if calls["n"] < len(steps) else (lambda st: st)
        calls["n"] += 1
        manager._kernel._state = dataclasses.replace(step(old), tick=old.tick + 1)

    with patch.object(Kernel, "tick_once", side_effect=_side_effect):
        manager.start()
        assert _poll_until(lambda: calls["n"] > len(steps) + 1)
    manager.stop()


def test_total_deaths_counts_a_body_that_dies_in_place_once():
    manager = V2EngineManager(PROD_DEFAULT, seed=42)
    victim = _living_id(manager._kernel._state)
    die = lambda st: dataclasses.replace(st, entities={**st.entities, victim: _kill_in_place(st.entities[victim])})
    _run_steps(manager, [die])
    assert manager.total_deaths == 1


def test_total_deaths_counts_a_dead_body_removed_later_once():
    manager = V2EngineManager(PROD_DEFAULT, seed=42)
    victim = _living_id(manager._kernel._state)
    die = lambda st: dataclasses.replace(st, entities={**st.entities, victim: _kill_in_place(st.entities[victim])})
    remove = lambda st: dataclasses.replace(st, entities={k: v for k, v in st.entities.items() if k != victim})
    _run_steps(manager, [die, remove])
    assert manager.total_deaths == 1


def test_total_deaths_does_not_count_a_removal_without_a_mortality_event():
    manager = V2EngineManager(PROD_DEFAULT, seed=42)
    victim = _living_id(manager._kernel._state)
    remove = lambda st: dataclasses.replace(st, entities={k: v for k, v in st.entities.items() if k != victim})
    _run_steps(manager, [remove])
    assert manager.total_deaths == 0


def test_total_deaths_never_counts_a_living_body_removed_even_with_a_mortality_event():
    manager = V2EngineManager(PROD_DEFAULT, seed=42)
    victim = _living_id(manager._kernel._state)

    def remove(st):
        manager.chronicle.on_events([SimulationEvent(event_type="demographic_mortality", event_category="lifecycle", tick=st.tick + 1, entity_id=victim,
                                                     severity="INFO", source_system="test", message="", payload={"cause": "OLD_AGE"})])
        return dataclasses.replace(st, entities={k: v for k, v in st.entities.items() if k != victim})

    _run_steps(manager, [remove])
    assert manager.total_deaths == 0


def test_after_a_tick_an_unknown_death_cause_is_settled_from_the_death_record():
    manager = V2EngineManager(PROD_DEFAULT, seed=42)
    victim = _living_id(manager._kernel._state)

    def die(st):
        manager.chronicle.on_events([SimulationEvent(event_type="body_died", event_category="lifecycle", tick=st.tick + 1, entity_id=victim,
                                                     severity="INFO", source_system="test", message="", payload={"cause": "unknown"})])
        body = _kill_in_place(st.entities[victim])
        body = dataclasses.replace(body, lifecycle=dataclasses.replace(body.lifecycle, death_reason="HAZARD"))
        return dataclasses.replace(st, entities={**st.entities, victim: body})

    _run_steps(manager, [die])
    rows = [r for d in manager.chronicle.days()[0] for r in d.rows.values() if r.body_id == victim]
    assert [r.cause for r in rows] == ["HAZARD"]


def test_total_deaths_does_not_count_a_body_already_dead_at_build():
    manager = V2EngineManager(PROD_DEFAULT, seed=42)
    state = manager._kernel._state
    victim = _living_id(state)
    manager._kernel._state = dataclasses.replace(state, entities={**state.entities, victim: _kill_in_place(state.entities[victim])})
    manager._death_tally.seed(manager._kernel._state)
    _run_steps(manager, [])
    assert manager.total_deaths == 0


def test_resets_keep_one_chronicle_listener_and_one_row_per_death():
    manager = V2EngineManager(PROD_DEFAULT, seed=42)
    listeners = len(manager._event_listeners)
    manager.reset()
    manager.reset()
    assert len(manager._event_listeners) == listeners
    assert manager._kernel._event_listeners is manager._event_listeners
    died = SimulationEvent(event_type="body_died", event_category="lifecycle", tick=1, entity_id=5, severity="INFO", source_system="test",
                           message="", payload={"cause": "COMBAT"})
    for cb in manager._kernel._event_listeners:
        cb([died])
    days, _ = manager.chronicle.days()
    assert sum(len(d.rows) for d in days) == 1
    manager.stop()


def test_engine_manager_reset_zeroes_spawn_death_counters():
    manager = V2EngineManager(PROD_DEFAULT, seed=42)
    spawned = {"done": False}

    def _side_effect():
        old = manager._kernel._state
        if not spawned["done"]:
            spawned["done"] = True
            entities = dict(old.entities)
            entities[999902] = _make_entity(999902)
            manager._kernel._state = dataclasses.replace(old, entities=entities, tick=old.tick + 1)
        else:
            manager._kernel._state = dataclasses.replace(old, tick=old.tick + 1)

    try:
        with patch.object(Kernel, "tick_once", side_effect=_side_effect):
            manager.start()
            assert _poll_until(lambda: manager.total_spawned >= 1)

        manager.reset()
        assert manager.total_spawned == 0
        assert manager.total_deaths == 0
    finally:
        # reset()'s _build() constructs a fresh Kernel (new QueueDrainWorker threads) --
        # must stop() again or those threads leak past this test.
        manager.stop()


def test_tick_listener_registered_before_snapshot_loses_no_tick():
    """Regression guard for stream_ws's registration-before-snapshot ordering
    (TCK-20260821-WS-ENTITY-DELTA-BROADCAST AC #3): a tick fired in the window between
    add_tick_listener and the initial get_state() snapshot must still be observed by the listener,
    not silently dropped."""
    manager = V2EngineManager(PROD_DEFAULT, seed=42)
    received = []
    try:
        # Mirrors stream_ws's own call order: register listener, then a tick fires, then
        # get_state() is read as the connect-time baseline snapshot.
        manager.add_tick_listener(lambda payload: received.append(payload))

        manager.start()
        assert _poll_until(lambda: len(received) > 0)

        _ = manager.get_state()
        assert len(received) > 0
    finally:
        manager.stop()


def test_delta_payload_is_none_or_dict_and_notify_listeners_receives_it():
    """The one call site of _notify_listeners in _run_loop must only fire with a non-None delta
    payload -- a quiet non-heartbeat tick must not invoke registered listeners at all."""
    manager = V2EngineManager(PROD_DEFAULT, seed=42)
    received = []
    try:
        manager.add_tick_listener(lambda payload: received.append(payload))
        manager.start()
        assert _poll_until(lambda: len(received) > 0)
        for payload in received:
            assert isinstance(payload, dict)
            assert "changed" in payload and "removed" in payload and "tick" in payload
    finally:
        manager.stop()


def test_stats_counters_non_decreasing_across_ticks():
    manager = V2EngineManager(PROD_DEFAULT, seed=42)
    remaining_ids = iter([999903, 999904, 999905])

    def _side_effect():
        old = manager._kernel._state
        new_id = next(remaining_ids, None)
        if new_id is None:
            manager._kernel._state = dataclasses.replace(old, tick=old.tick + 1)
            return
        entities = dict(old.entities)
        entities[new_id] = _make_entity(new_id)
        manager._kernel._state = dataclasses.replace(old, entities=entities, tick=old.tick + 1)

    try:
        with patch.object(Kernel, "tick_once", side_effect=_side_effect):
            manager.start()
            # Sample until all three spawns are counted, under one timeout. The engine thread can
            # spawn two bodies between two polls, so waiting for three separate rises could hang.
            samples = [manager.total_spawned]
            deadline = time.time() + 2.0
            while samples[-1] < 3 and time.time() < deadline:
                time.sleep(0.01)
                samples.append(manager.total_spawned)
            assert samples == sorted(samples)
            assert samples[-1] == 3
    finally:
        manager.stop()


def test_reset_clears_the_read_cache_so_a_reused_id_is_not_hidden():
    """TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD: a reset world reuses
    entity ids; a dead id remembered from the old world must not hide its new body's death."""
    manager = V2EngineManager(PROD_DEFAULT, seed=42)
    try:
        manager.read_cache._reported_dead_ids.add(1)
        manager.reset()
        assert manager.read_cache._reported_dead_ids == set()
    finally:
        manager.stop()
