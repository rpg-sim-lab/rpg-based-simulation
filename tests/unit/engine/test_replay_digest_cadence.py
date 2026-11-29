"""The replay state hash follows a declared cadence (TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE, PERF-D5 amendment
2026-11-29): with `replay_digest_every_tick` off, an `audit_mode` run hashes at tick 0 (`RUN_START`), every 100 ticks and at the end, and
a live run only at the end. With the switch on, the per-tick digest behaves as it did before. The final hash does not depend on either.
"""
from __future__ import annotations

import dataclasses
import json
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional
from unittest.mock import patch

import pytest

from src.certification.harness import CertificationHarness
from src.config.loader import ConfigLoader
from src.config.profiles import HardwareClass, RuntimeProfile, SignalContract
from src.core.governance import RuntimeMode
from src.core.state import AuthoritativeState, RegionState
from src.engine.checkpoint import (
    PROOF_DIGEST_SCHEME, REPLAY_DIGEST_CADENCE_TICKS, CanonicalFragmentMemo, CanonicalHashScheduler,
    CanonicalStateHasher, DigestStatus,
)
from src.engine.kernel import Kernel
from src.engine.policy import GovernorPolicy
from src.platform.rng import DeterministicRNG
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.unit.engine.canonical_reference import reference_digest
from tests.unit.engine.test_proof_digest_contract import _cached_objects
from tools.test_architecture.rpg_gate_run import build_kernel

WORLDS = ["frontier_living_world", "crowded_frontier"]
LONG_TICKS = 201  # two cadence ticks (100, 200) and one tick past the second
COMPUTED = DigestStatus.COMPUTED.value
SKIPPED_BY_CADENCE = DigestStatus.NOT_COMPUTED_CADENCE.value
SKIPPED_BY_POLICY = DigestStatus.NOT_COMPUTED_LIVE_POLICY.value


def _set_every_tick(kernel: Kernel, value: bool) -> None:
    kernel._profile = kernel._profile.model_copy(update={"replay_digest_every_tick": value})


def _profile(**changes: Any) -> RuntimeProfile:
    return RuntimeProfile(**{
        "name": "cadence_test", "hardware_class": HardwareClass.CLASS_C, "max_ram_mb": 512, "max_cpu_percent": 50,
        "max_worker_count": 0, "max_queue_depth": 100, "max_replay_buffer_kb": 1024,
        "max_observability_budget_percent": 5, "max_tick_budget_ms": 100.0, "sampling_interval_ticks": 1, **changes,
    })


def _state(tick: int = 0) -> AuthoritativeState:
    region = RegionState(id="r1", name="Region 1", kind="FOREST", bounds=(0, 0, 100, 100), hazard_level=0.1)
    return AuthoritativeState(
        tick=tick, seed=12345, world_time=0, regions={"r1": region}, next_entity_id=1, next_node_id=1000,
        terrain={(x, y): "FLOOR" for x in range(0, 10) for y in range(0, 10)},
    )


def _small_kernel(*, tick: int = 0, every_tick: bool = False, profile: Optional[RuntimeProfile] = None,
                  governor: Any = None, **flags: Any) -> Kernel:
    state = _state(tick)
    kernel = Kernel(profile or _profile(), state, DeterministicRNG(state.seed), governor=governor,
                    flags={"no_frame_pacing": True, **flags})
    _set_every_tick(kernel, every_tick)
    return kernel


def _run_events(kernel: Kernel, ticks: int) -> List[Any]:
    """Every replay event of `ticks` real ticks; the real emit still runs."""
    events: List[Any] = []
    real_emit = kernel._replay.emit

    def spy(event, policy):
        events.append(event)
        return real_emit(event, policy)

    kernel._replay.emit = spy
    try:
        for _ in range(ticks):
            kernel.tick_once()
    finally:
        kernel._replay.emit = real_emit
    return events


def _of_type(events: List[Any], event_type: str) -> List[Any]:
    return [e for e in events if e.event_type == event_type]


# ---------------------------------------------------------------------------
# The rule itself, at the scheduler
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("every_tick", [False, True])
@pytest.mark.parametrize("audit", [False, True])
@pytest.mark.parametrize("mode", [RuntimeMode.NORMAL, RuntimeMode.CONSTRAINED, RuntimeMode.DEGRADED, RuntimeMode.SURVIVAL])
@pytest.mark.parametrize("tick", [0, 1, 99, 100, 101, 200])
def test_the_scheduler_decides_the_replay_digest(tick: int, mode: RuntimeMode, audit: bool, every_tick: bool):
    policy = GovernorPolicy.from_mode(mode)
    memo = CanonicalFragmentMemo()
    calls: List[Dict[str, Any]] = []
    original = CanonicalHashScheduler.compute_digest

    def spy(self, state, at_tick, reason="", **kwargs):
        calls.append({"reason": reason, "memo": kwargs.get("memo")})
        return original(self, state, at_tick, reason, **kwargs)

    with patch.object(CanonicalHashScheduler, "compute_digest", spy):
        digest = CanonicalHashScheduler().replay_digest(
            _state(), tick, policy=policy, audit_mode=audit, every_tick=every_tick, memo=memo)

    if not policy.replay_allowed or not (audit or policy.replay_richness == "FULL"):
        expected, used_memo = SKIPPED_BY_POLICY, None
    elif every_tick:
        expected, used_memo = COMPUTED, memo
    elif audit and tick % 100 == 0:
        expected, used_memo = COMPUTED, None
    else:
        expected, used_memo = SKIPPED_BY_CADENCE, None

    assert (digest.status.value, digest.tick, digest.scheme) == (expected, tick, PROOF_DIGEST_SCHEME)
    if expected == COMPUTED:
        assert [c["reason"] for c in calls] == ["replay"] and calls[0]["memo"] is used_memo
        assert digest.value == CanonicalStateHasher.get_hash(_state())
    else:
        assert calls == [] and digest.value is None


def test_the_cadence_is_its_own_constant_of_100_ticks():
    assert REPLAY_DIGEST_CADENCE_TICKS == 100


@pytest.mark.parametrize("tick,audit,mode,expected", [
    (0, True, RuntimeMode.NORMAL, True),
    (0, True, RuntimeMode.DEGRADED, True),
    (0, True, RuntimeMode.SURVIVAL, False),
    (0, False, RuntimeMode.NORMAL, False),
    (1, True, RuntimeMode.NORMAL, False),
    (100, True, RuntimeMode.NORMAL, False),
])
def test_the_scheduler_decides_the_run_start_digest(tick: int, audit: bool, mode: RuntimeMode, expected: bool):
    state = _state(tick)
    digest = CanonicalHashScheduler().run_start_digest(state, policy=GovernorPolicy.from_mode(mode), audit_mode=audit)
    if expected:
        assert (digest.tick, digest.value) == (0, CanonicalStateHasher.get_hash(state))
    else:
        assert digest is None


# ---------------------------------------------------------------------------
# AC1: switch off, audit, a real world over 201 ticks
# ---------------------------------------------------------------------------

class _LongRun:
    """One real audit-mode run of `LONG_TICKS`; keeps what the assertions need after the kernel is shut down."""

    def __init__(self, world: str, every_tick: bool) -> None:
        run_id = f"cadence_{world}_{int(every_tick)}_{id(self)}"
        run_dir = Path("data") / "runs" / run_id
        kernel = build_kernel(world, 42, run_id)
        _set_every_tick(kernel, every_tick)
        self.events: List[Any] = []
        self.references: Dict[Any, tuple] = {}  # (event type, tick) -> (fresh get_hash, reference digest) at emit time
        self.digest_calls: List[tuple] = []
        self.memo_audits = 0
        real_emit = kernel._replay.emit

        def spy_emit(event, policy):
            if event.event_type in ("RUN_START", "TICK_END"):
                self.events.append(event)
                if event.payload["hash"] is not None and not every_tick:
                    self.references[(event.event_type, event.tick)] = (
                        CanonicalStateHasher.get_hash(kernel.state), reference_digest(kernel.state))
            return real_emit(event, policy)

        original = CanonicalHashScheduler.compute_digest

        def spy_digest(sched, state, tick, reason="", **kwargs):
            self.digest_calls.append((tick, reason, kwargs.get("memo") is not None))
            return original(sched, state, tick, reason, **kwargs)

        original_audit = CanonicalFragmentMemo.raise_if_stale

        def spy_audit(memo, tick, period):
            self.memo_audits += 1
            return original_audit(memo, tick, period)

        kernel._replay.emit = spy_emit
        try:
            with patch.object(CanonicalFragmentMemo, "raise_if_stale", spy_audit):
                with patch.object(CanonicalHashScheduler, "compute_digest", spy_digest):
                    for _ in range(LONG_TICKS):
                        kernel.tick_once()
            self.memo_len = len(kernel._canonical_memo)
            state = kernel.state
            self.final_hash = CanonicalStateHasher.get_hash(state)
            saved = [(h, h._canonical_cache) for h in _cached_objects(state)]
            for holder, _ in saved:
                object.__setattr__(holder, "_canonical_cache", None)
            self.cold_final_hash = CanonicalStateHasher.get_hash(state)
            for holder in _cached_objects(state):
                object.__setattr__(holder, "_canonical_cache", None)
            self.cold_reference = reference_digest(state)
            self.cleared = len(saved)
        finally:
            self.shutdown_hash = kernel.shutdown().final_hash
        self.chunk_events = [e for p in sorted(run_dir.glob("chunk_*.json")) for e in json.loads(p.read_text())]
        shutil.rmtree(run_dir, ignore_errors=True)


@pytest.fixture(scope="module")
def long_runs():
    """(world, switch) -> run, built once per module on first use."""
    built: Dict[tuple, _LongRun] = {}

    def get(world: str, every_tick: bool) -> _LongRun:
        if (world, every_tick) not in built:
            built[(world, every_tick)] = _LongRun(world, every_tick)
        return built[(world, every_tick)]

    return get


@pytest.mark.resource_budget_large
def test_an_audit_run_hashes_tick_0_and_every_100th_tick_only(long_runs):
    run = long_runs("frontier_living_world", False)
    starts, ends = _of_type(run.events, "RUN_START"), _of_type(run.events, "TICK_END")

    assert [(e.system, e.tick) for e in starts] == [("KERNEL", 0)]
    assert run.events[0] is starts[0], "RUN_START must come before the first tick's own events"
    assert [e.tick for e in ends] == list(range(1, LONG_TICKS + 1))
    computed = [starts[0]] + [e for e in ends if e.payload["hash"] is not None]
    assert [e.tick for e in computed] == [0, 100, 200]
    for event in computed:
        fresh, reference = run.references[(event.event_type, event.tick)]
        assert event.payload == {"hash": fresh, "scheme": PROOF_DIGEST_SCHEME, "digest_status": COMPUTED}
        assert fresh == reference
    for event in ends:
        if event.tick not in (100, 200):
            assert event.payload == {"hash": None, "scheme": PROOF_DIGEST_SCHEME, "digest_status": SKIPPED_BY_CADENCE}
    assert run.digest_calls == [(0, "replay", False), (100, "replay", False), (200, "replay", False)]
    assert run.memo_len == 0 and run.memo_audits == 0


@pytest.mark.resource_budget_large
def test_run_start_is_in_the_written_replay_chunk(long_runs):
    run = long_runs("frontier_living_world", False)
    written = [e for e in run.chunk_events if e["event_type"] == "RUN_START"]
    assert len(written) == 1
    assert (written[0]["system"], written[0]["tick"]) == ("KERNEL", 0)
    assert written[0]["payload"] == {
        "hash": run.references[("RUN_START", 0)][0], "scheme": PROOF_DIGEST_SCHEME, "digest_status": COMPUTED}
    assert run.chunk_events[0] == written[0]


@pytest.mark.resource_budget_large
@pytest.mark.parametrize("world", WORLDS)
def test_the_final_hash_does_not_depend_on_the_switch_or_on_cached_dicts(long_runs, world: str):
    off, on = long_runs(world, False), long_runs(world, True)
    assert off.final_hash == on.final_hash
    for run in (off, on):
        assert run.cleared > 0, "no canonical cache was populated, so clearing them showed nothing"
        assert run.cold_final_hash == run.cold_reference == run.final_hash == run.shutdown_hash
    # the switch on is the per-tick trail: every tick computed, and at the cadence ticks the same values as with the switch off
    on_ends = {e.tick: e.payload["hash"] for e in _of_type(on.events, "TICK_END")}
    assert len(on_ends) == LONG_TICKS and all(on_ends.values())
    assert on.memo_audits == LONG_TICKS and on.memo_len > 0
    for event in _of_type(off.events, "TICK_END"):
        if event.payload["hash"] is not None:
            assert event.payload["hash"] == on_ends[event.tick]
    assert [e.payload for e in _of_type(on.events, "RUN_START")] == [e.payload for e in _of_type(off.events, "RUN_START")]


# ---------------------------------------------------------------------------
# RUN_START: when it is emitted
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("every_tick", [False, True])
def test_run_start_is_emitted_once_with_the_switch_off_or_on(every_tick: bool):
    kernel = _small_kernel(audit_mode=True, every_tick=every_tick)
    expected = CanonicalStateHasher.get_hash(kernel.state)
    events = _run_events(kernel, 3)
    kernel.shutdown()
    assert [e.payload["hash"] for e in _of_type(events, "RUN_START")] == [expected]
    assert events[0].event_type == "RUN_START"


def test_a_kernel_started_after_tick_0_emits_no_run_start():
    kernel = _small_kernel(tick=1, audit_mode=True)
    events = _run_events(kernel, 2)
    kernel.shutdown()
    assert _of_type(events, "RUN_START") == []


def test_an_audit_run_with_replay_off_emits_nothing_and_hashes_nothing_in_the_tick():
    kernel = _small_kernel(audit_mode=True, no_replay=True)
    with patch.object(CanonicalStateHasher, "get_hash") as get_hash:
        events = _run_events(kernel, 2)
        assert get_hash.call_count == 0
    kernel.shutdown()
    assert _of_type(events, "RUN_START") == [] and _of_type(events, "TICK_END") == []


def test_an_audit_run_in_degraded_still_hashes_at_the_cadence_tick():
    kernel = _small_kernel(tick=100, audit_mode=True)
    kernel._current_policy = GovernorPolicy.from_mode(RuntimeMode.DEGRADED)
    emitted: List[Any] = []
    with patch.object(kernel._replay, "emit", side_effect=lambda event, policy: emitted.append(event)):
        kernel._phase_persistence()
    expected = CanonicalStateHasher.get_hash(kernel.state)
    kernel.shutdown()
    assert emitted[0].payload == {"hash": expected, "scheme": PROOF_DIGEST_SCHEME, "digest_status": COMPUTED}


# ---------------------------------------------------------------------------
# AC2 and AC6: a live run
# ---------------------------------------------------------------------------

LIVE_VARIANTS = {
    "pinned_governor_and_zeroed_signals": lambda: _small_kernel(governor=PinnedNormalGovernor()),
    "canonical_signal_contract_without_audit": lambda: _small_kernel(
        profile=_profile(signal_contract=SignalContract.CANONICAL), governor=PinnedNormalGovernor()),
}


@pytest.mark.parametrize("variant", sorted(LIVE_VARIANTS))
def test_a_live_run_hashes_nothing_inside_a_tick(variant: str):
    kernel = LIVE_VARIANTS[variant]()
    with patch.object(CanonicalStateHasher, "get_hash") as get_hash:
        events = _run_events(kernel, 3)
        assert get_hash.call_count == 0
    kernel.shutdown()
    assert _of_type(events, "RUN_START") == []
    ends = _of_type(events, "TICK_END")
    assert [(e.payload["hash"], e.payload["digest_status"]) for e in ends] == [(None, SKIPPED_BY_CADENCE)] * 3


@pytest.mark.parametrize("mode,expected", [
    (RuntimeMode.NORMAL, [SKIPPED_BY_CADENCE]),
    (RuntimeMode.DEGRADED, [SKIPPED_BY_POLICY]),
    (RuntimeMode.SURVIVAL, []),
])
@pytest.mark.parametrize("tick", [0, 100])
def test_a_live_run_status_per_mode_with_the_switch_off(mode: RuntimeMode, expected: List[str], tick: int):
    """Richness (FULL in NORMAL, MINIMAL in DEGRADED) only picks the status when the switch is off; neither one hashes."""
    kernel = _small_kernel(tick=tick)
    kernel._current_policy = GovernorPolicy.from_mode(mode)
    emitted: List[Any] = []
    with patch.object(CanonicalStateHasher, "get_hash") as get_hash:
        with patch.object(kernel._replay, "emit", side_effect=lambda event, policy: emitted.append(event)):
            kernel._emit_run_start()
            kernel._phase_persistence()
        assert get_hash.call_count == 0
    kernel.shutdown()
    assert [e.event_type for e in emitted] == ["TICK_END"] * len(expected)
    assert [e.payload["digest_status"] for e in emitted] == expected
    assert [e.payload["hash"] for e in emitted] == [None] * len(expected)


# ---------------------------------------------------------------------------
# The switch itself
# ---------------------------------------------------------------------------

def test_the_switch_is_off_by_default_and_read_from_the_environment(monkeypatch):
    assert _profile().replay_digest_every_tick is False
    monkeypatch.delenv("RPG_REPLAY_DIGEST_EVERY_TICK", raising=False)
    assert ConfigLoader.load_profile().replay_digest_every_tick is False
    monkeypatch.setenv("RPG_REPLAY_DIGEST_EVERY_TICK", "true")
    assert ConfigLoader.load_profile().replay_digest_every_tick is True


@pytest.mark.parametrize("every_tick", [False, True])
def test_the_switch_survives_the_certification_baseline_profile_rebuild(tmp_path: Path, every_tick: bool):
    """`CertificationHarness._get_baseline_hash` rebuilds its profile from `model_dump()`."""
    harness = CertificationHarness(_profile(replay_digest_every_tick=every_tick), output_dir=str(tmp_path))
    seen: List[bool] = []
    original = CanonicalHashScheduler.replay_digest

    def spy(self, state, tick, **kwargs):
        seen.append(kwargs["every_tick"])
        return original(self, state, tick, **kwargs)

    with patch.object(CanonicalHashScheduler, "replay_digest", spy):
        harness._get_baseline_hash(_state(1), 2)
    assert seen and set(seen) == {every_tick}
