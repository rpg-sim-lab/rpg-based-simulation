"""The kernel's run observers: who is built, what reaches them, and that each is closed once after the recorder."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from src.config.profiles import HardwareClass, RuntimeProfile
from src.core.state import AuthoritativeState
from src.engine.kernel import Kernel
from src.engine.run_observer import RunObserverContext, build_run_observers, close_run_observers
from src.observability.config import ObservabilityConfig, ObservabilityMode
from src.observability.events import SimulationEvent


class _Observer:
    def __init__(self, calls=None, name="a", raise_on=()):
        self.calls = [] if calls is None else calls
        self.name = name
        self.raise_on = raise_on

    def on_envelope(self, envelope):
        self.calls.append((self.name, "envelope", envelope.event_type))
        if "envelope" in self.raise_on:
            raise RuntimeError("observer exploded")

    def close(self):
        self.calls.append((self.name, "close", None))
        if "close" in self.raise_on:
            raise RuntimeError("close exploded")


def _kernel(observers, run_id="run-observer-test"):
    profile = RuntimeProfile(name="test", hardware_class=HardwareClass.CLASS_B, max_ram_mb=1024, max_tick_budget_ms=500, max_cpu_percent=50.0,
                             max_worker_count=0, max_queue_depth=64, max_replay_buffer_kb=0, max_observability_budget_percent=5.0)
    return Kernel(profile, AuthoritativeState(tick=0, seed=42), MagicMock(), run_id=run_id, flags={"no_replay": True}, run_observers=observers)


def _event(kind="probe"):
    return SimulationEvent(event_type=kind, event_category="lifecycle", tick=1, severity="INFO", source_system="test", message="", entity_id=1)


def test_no_observer_is_built_with_observability_off(monkeypatch):
    monkeypatch.setattr(ObservabilityConfig, "get_mode", lambda: ObservabilityMode.OFF)
    built = []
    kernel = _kernel([built.append])
    try:
        assert kernel.run_observers == () and built == []
    finally:
        kernel.shutdown()


def test_each_factory_gets_the_run_id_and_run_dir_and_a_none_is_skipped():
    seen, observer = [], _Observer()

    def nothing(context):
        seen.append(context)
        return None

    def something(context):
        seen.append(context)
        return observer

    kernel = _kernel([nothing, something])
    try:
        assert kernel.run_observers == (observer,)
        assert [c.run_id for c in seen] == ["run-observer-test"] * 2
        assert seen[0] == seen[1] and seen[0].run_dir == kernel.event_recorder.run_dir
    finally:
        kernel.shutdown()


def test_envelopes_reach_observers_in_order_and_a_raising_one_is_counted_without_stopping_the_next():
    calls = []
    kernel = _kernel([lambda c: _Observer(calls, "first", raise_on=("envelope",)), lambda c: _Observer(calls, "second")])
    worker = kernel.event_recorder._worker
    thread = worker._thread
    kernel.event_recorder.record(_event())
    for _ in range(200):
        if ("second", "envelope", "probe") in calls:
            break
        thread.join(timeout=0.01)
    probes = [c[0] for c in calls if c[2] == "probe"]
    failures = worker.failure_count
    kernel.shutdown()
    assert probes == ["first", "second"]
    assert failures >= 1


def test_the_drain_thread_has_ended_and_every_envelope_arrived_before_close():
    at_close = {}

    class _Checking(_Observer):
        def close(self):
            at_close["thread_alive"] = thread.is_alive()
            at_close["recorded"] = [c[2] for c in self.calls]
            super().close()

    observer = _Checking()
    kernel = _kernel([lambda c: observer])
    thread = kernel.event_recorder._worker._thread  # stop() clears the worker's reference even when the thread still runs, so keep the object
    for n in range(20):
        kernel.event_recorder.record(_event(f"probe{n}"))
    kernel.shutdown()
    assert at_close["thread_alive"] is False
    assert [k for k in at_close["recorded"] if k.startswith("probe")] == [f"probe{n}" for n in range(20)]


def test_close_runs_once_per_observer_also_when_an_earlier_one_raises():
    calls = []
    kernel = _kernel([lambda c: _Observer(calls, "first", raise_on=("close",)), lambda c: _Observer(calls, "second")])
    kernel.shutdown()
    assert [c[0] for c in calls if c[1] == "close"] == ["first", "second"]


def test_a_raising_factory_stops_construction_and_closes_those_already_built():
    calls = []

    def broken(context):
        raise ValueError("no observer for you")

    with pytest.raises(ValueError, match="no observer for you"):
        _kernel([lambda c: _Observer(calls), broken])
    assert calls == [("a", "close", None)]


def test_the_two_seams_work_without_a_kernel():
    observer = _Observer()
    built = build_run_observers([lambda c: observer, lambda c: None], RunObserverContext("r", None))
    close_run_observers(built)
    assert built == (observer,) and observer.calls == [("a", "close", None)]


def test_the_simq_observer_takes_an_envelope_after_close_without_raising(tmp_path, monkeypatch):
    from src.observability.events import ObservabilityEventEnvelope
    from src.simulation_quality.wiring import build_simq_observer

    monkeypatch.setenv("QUALITY_FEED_MODE", "inprocess")
    monkeypatch.delenv("QUALITY_SCORING_DISABLED", raising=False)
    observer = build_simq_observer(RunObserverContext("late-envelope", str(tmp_path)))
    observer.close()
    observer.on_envelope(ObservabilityEventEnvelope.from_simulation_event(_event("combat_hard_law_violation"), run_id="late-envelope"))
