"""The replay manifest names the ticks with no replay event and counts every other silent loss
(TCK-20261224-REPLAY-CHUNKS-SKIP-SURVIVAL-TICKS-AND-THE-MANIFEST-REPORTS-NO-LOSS).

Before, a run that spent ticks in SURVIVAL wrote chunks without those ticks while `manifest.json` said `dropped_events: 0`. Every tick label in
the manifest is the tick that ran: the `REFINED_UPDATE` tick, one less than the tick `on_tick_end` receives.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, Optional

import pytest

from src.config.profiles import HardwareClass, RuntimeProfile
from src.core.diagnostic import TraceEvent
from src.core.governance import RuntimeMode
from src.core.replay_modes import ReplayMode
from src.core.state import AuthoritativeState, RegionState
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.policy import GovernorPolicy
from src.engine.replay_manager import ReplayManager
from src.engine.replay_sink import ReplaySink
from src.platform.rng import DeterministicRNG
from tests.helpers.kernel_pinning import PinnedNormalGovernor

NORMAL = GovernorPolicy.from_mode(RuntimeMode.NORMAL)
NONE_MISSING = {"ranges": [], "total": 0}


def _manifest(run_dir: Path) -> Dict[str, Any]:
    return json.loads((run_dir / "manifest.json").read_text())


def _event(tick: int) -> TraceEvent:
    return TraceEvent(tick=tick, system="KERNEL", event_type="REFINED_UPDATE", payload={"tick": tick})


def _drive(manager: ReplayManager, ran_ticks: int, silent: Iterable[int] = (), events_per_tick: int = 1) -> Dict[str, Any]:
    """Runs `ran_ticks` ticks the way the kernel calls the manager: events for the tick that ran, then `on_tick_end(tick + 1)`."""
    silent = set(silent)
    for tick in range(ran_ticks):
        if tick not in silent:
            for _ in range(events_per_tick):
                manager.emit(_event(tick), NORMAL)
        manager.on_tick_end(tick + 1)
    manager.finalize()
    return _manifest(manager._run_dir)


def _manager(run_dir: Path, **kwargs: Any) -> ReplayManager:
    return ReplayManager(run_dir=run_dir, profile_name="test", **kwargs)


# --- Ticks without a replay event -----------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("silent,expected", [
    ((), NONE_MISSING),
    (range(10, 20), {"ranges": [[10, 19]], "total": 10}),
    ([3, 4, 30], {"ranges": [[3, 4], [30, 30]], "total": 3}),
    (range(45, 50), {"ranges": [[45, 49]], "total": 5}),
    ([0], {"ranges": [[0, 0]], "total": 1}),
])
def test_ticks_with_no_kept_event_are_listed_as_ranges(tmp_path, silent, expected):
    assert _drive(_manager(tmp_path), 50, silent)["ticks_without_replay"] == expected


def test_a_tick_whose_only_event_the_policy_filters_is_listed(tmp_path):
    manager = _manager(tmp_path)
    survival = GovernorPolicy.from_mode(RuntimeMode.SURVIVAL)
    manager.emit(_event(0), NORMAL)
    manager.on_tick_end(1)
    manager.emit(_event(1), survival)
    manager.on_tick_end(2)
    manager.finalize()
    assert _manifest(tmp_path)["ticks_without_replay"] == {"ranges": [[1, 1]], "total": 1}


def test_a_tick_with_events_but_no_kept_refined_update_is_listed(tmp_path):
    """A tick counts as recorded only when its REFINED_UPDATE was kept; a RUN_START or TICK_END alone does not make it complete."""
    manager = _manager(tmp_path)
    manager.emit(TraceEvent(tick=0, system="KERNEL", event_type="RUN_START", payload={}), NORMAL)
    manager.on_tick_end(1)
    manager.emit(_event(1), NORMAL)
    manager.emit(TraceEvent(tick=2, system="KERNEL", event_type="TICK_END", payload={}), NORMAL)
    manager.on_tick_end(2)
    manager.finalize()
    assert _manifest(tmp_path)["ticks_without_replay"] == {"ranges": [[0, 0]], "total": 1}


def test_a_tick_whose_only_event_is_truncated_is_listed_and_dropped(tmp_path):
    manager = _manager(tmp_path, buffer_capacity_kb=1, replay_mode=ReplayMode.FORENSIC_SHORT_RUN, rotation_threshold=2.0)
    manifest = _drive(manager, 6, events_per_tick=1)
    # Capacity 4 events, no rotation before finalize: ticks 4 and 5 lose their only event.
    assert manifest["ticks_without_replay"] == {"ranges": [[4, 5]], "total": 2}
    assert manifest["metrics"]["dropped_events"] == 2
    assert manifest["metrics"]["evicted_events"] == 0


# --- Other silent losses --------------------------------------------------------------------------------------------------------------------


def test_an_evicted_event_raises_its_own_count_and_not_dropped_events(tmp_path):
    manager = _manager(tmp_path, buffer_capacity_kb=1, rotation_threshold=2.0)  # EVICT_OLDEST, 4 events, no early rotation
    metrics = _drive(manager, 6)["metrics"]
    assert (metrics["evicted_events"], metrics["dropped_events"]) == (2, 0)


def test_a_clean_run_reports_no_loss(tmp_path):
    manifest = _drive(_manager(tmp_path), 250)
    assert manifest["ticks_without_replay"] == NONE_MISSING
    assert manifest["status"] == "COMPLETED"
    assert manifest["unwritten_chunks"] == []
    assert (manifest["metrics"]["dropped_events"], manifest["metrics"]["evicted_events"]) == (0, 0)


class _RefusingSink(ReplaySink):
    def persist_chunk(self, chunk_id, events):
        return False if chunk_id == 1 else super().persist_chunk(chunk_id, events)


def _refusing_sink(run_dir: Path) -> ReplaySink:
    return _RefusingSink(run_dir)


def _sink_whose_second_chunk_path_is_a_directory(run_dir: Path) -> ReplaySink:
    (run_dir / "chunk_0001.json").mkdir()  # the real write then fails with IsADirectoryError
    return ReplaySink(run_dir)


@pytest.mark.parametrize("make_sink", [_refusing_sink, _sink_whose_second_chunk_path_is_a_directory])
def test_a_failed_chunk_write_is_listed_with_its_ticks(tmp_path, make_sink):
    manager = _manager(tmp_path, chunk_tick_limit=10)
    manager._sink = make_sink(tmp_path)
    manifest = _drive(manager, 25)
    assert manifest["unwritten_chunks"] == [{"id": 1, "start_tick": 10, "end_tick": 20, "event_count": 11, "cause": "write_failed"}]
    assert [(c["id"], c["start_tick"], c["end_tick"]) for c in manifest["chunks"]] == [(0, 0, 9), (2, 21, 24)]


class _ManifestRefusingSink(ReplaySink):
    def write_manifest(self, manifest_data):
        return False


def test_a_failed_manifest_write_after_a_written_chunk_is_not_a_failed_chunk(tmp_path):
    manager = _manager(tmp_path, chunk_tick_limit=10)
    manager._sink = _ManifestRefusingSink(tmp_path)
    for tick in range(25):
        manager.emit(_event(tick), NORMAL)
        manager.on_tick_end(tick + 1)
    manager._executor.shutdown(wait=True)
    assert manager._unwritten_chunks == []


def test_a_skipped_final_rotation_is_counted(tmp_path):
    manager = _manager(tmp_path, chunk_tick_limit=100)
    for tick in range(7):
        manager.emit(_event(tick), NORMAL)
        manager.on_tick_end(tick + 1)
    manager.finalize(timeout_s=0.55)  # under the 0.6 s needed for the final rotation, over the time finalize takes
    manifest = _manifest(tmp_path)
    assert manifest["status"] == "SKIPPED_TIMEOUT"
    assert manifest["unwritten_chunks"] == [{"id": 0, "start_tick": 0, "end_tick": 6, "event_count": 7, "cause": "final_rotation_skipped"}]


# --- Chunk tick ranges -----------------------------------------------------------------------------------------------------------------------


def test_chunk_ranges_use_the_tick_that_ran_and_the_last_chunk_ends_at_its_last_tick(tmp_path):
    manifest = _drive(_manager(tmp_path, chunk_tick_limit=100), 350)
    # Rotation timing is unchanged: chunk 0 holds 100 ticks, later chunks 101 (stated, not fixed).
    ranges = [(c["start_tick"], c["end_tick"]) for c in manifest["chunks"]]
    assert ranges == [(0, 99), (100, 200), (201, 301), (302, 349)]
    for chunk, (first, last) in zip(manifest["chunks"], ranges):
        events = json.loads((tmp_path / f"chunk_{chunk['id']:04d}.json").read_text())
        assert [e["tick"] for e in events if e["event_type"] == "REFINED_UPDATE"] == list(range(first, last + 1))


def test_a_run_that_starts_at_tick_one_starts_its_first_chunk_there(tmp_path):
    manager = _manager(tmp_path, chunk_tick_limit=100)
    for tick in range(1, 150):
        manager.emit(_event(tick), NORMAL)
        manager.on_tick_end(tick + 1)
    manager.finalize()
    manifest = _manifest(tmp_path)
    assert [(c["start_tick"], c["end_tick"]) for c in manifest["chunks"]] == [(1, 99), (100, 149)]
    assert manifest["ticks_without_replay"] == NONE_MISSING


def test_a_chunk_after_a_silent_rotation_tick_starts_after_the_previous_chunk(tmp_path):
    manifest = _drive(_manager(tmp_path, chunk_tick_limit=100), 150, silent=range(95, 105))
    ranges = [(c["start_tick"], c["end_tick"]) for c in manifest["chunks"]]
    assert ranges[0][0] == 0 and ranges[-1][1] == 149
    assert all(nxt[0] == prev[1] + 1 for prev, nxt in zip(ranges, ranges[1:]))
    assert manifest["ticks_without_replay"] == {"ranges": [[95, 104]], "total": 10}


# --- Real kernel ----------------------------------------------------------------------------------------------------------------------------


class _SurvivalSpanGovernor(PinnedNormalGovernor):
    """NORMAL, except SURVIVAL for the ticks in `span` (ticks that ran)."""

    def __init__(self, span: Optional[range]):
        super().__init__()
        self._span = span or range(0)

    def evaluate(self, profile, signals, status, current_tick, opt_profile=None):
        policy = super().evaluate(profile, signals, status, current_tick, opt_profile=opt_profile)
        return GovernorPolicy.from_mode(RuntimeMode.SURVIVAL) if current_tick in self._span else policy


def _profile() -> RuntimeProfile:
    return RuntimeProfile(
        name="lost_ticks_test", hardware_class=HardwareClass.CLASS_C, max_ram_mb=512, max_cpu_percent=50, max_worker_count=0,
        max_queue_depth=100, max_replay_buffer_kb=1024, max_observability_budget_percent=5, max_tick_budget_ms=1e9, sampling_interval_ticks=1,
    )


def _state() -> AuthoritativeState:
    region = RegionState(id="r1", name="Region 1", kind="FOREST", bounds=(0, 0, 100, 100), hazard_level=0.1)
    return AuthoritativeState(
        tick=0, seed=12345, world_time=0, regions={"r1": region}, next_entity_id=1, next_node_id=1000,
        terrain={(x, y): "FLOOR" for x in range(0, 10) for y in range(0, 10)},
    )


def _kernel_run(run_dir: Path, ticks: int, span: Optional[range] = None, **flags: Any) -> Dict[str, Any]:
    state = _state()
    replay = ReplayManager(run_dir=run_dir, profile_name="lost_ticks_test")
    kernel = Kernel(_profile(), state, DeterministicRNG(state.seed), governor=_SurvivalSpanGovernor(span), executor=LocalSequentialExecutor(),
                    replay=replay, flags={"audit_mode": True, "no_frame_pacing": True, **flags})
    try:
        for _ in range(ticks):
            kernel.tick_once()
    finally:
        kernel.shutdown()
    return _manifest(run_dir)


def test_a_real_run_forced_into_survival_lists_exactly_that_span(tmp_path):
    manifest = _kernel_run(tmp_path, 40, span=range(10, 20))
    assert manifest["ticks_without_replay"] == {"ranges": [[10, 19]], "total": 10}
    ticks_in_chunks = {e["tick"] for p in tmp_path.glob("chunk_*.json") for e in json.loads(p.read_text()) if e["event_type"] == "REFINED_UPDATE"}
    assert ticks_in_chunks == set(range(40)) - set(range(10, 20))


def test_a_real_run_without_survival_lists_no_tick(tmp_path):
    manifest = _kernel_run(tmp_path, 40)
    assert manifest["ticks_without_replay"] == NONE_MISSING
    assert manifest["chunks"][-1]["end_tick"] == 39


def test_a_no_replay_run_writes_no_event_and_does_not_claim_a_complete_stream(tmp_path):
    manifest = _kernel_run(tmp_path, 25, no_replay=True)
    assert not list(tmp_path.glob("chunk_*.json"))
    assert manifest["ticks_without_replay"] == {"ranges": [[0, 24]], "total": 25}
