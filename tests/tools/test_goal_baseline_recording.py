"""The goal baseline's recording is read-only (TCK-20261225-COUNT-THE-WINNING-GOAL-AND-TIME-SAVED-MOMENTS-BEFORE-AMBITIONS): a real Kernel run with the
trace, the pass counters, the blocker-win rows and the shared-tile listing hashes the same, tick by tick, as the run without them."""

from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.strategic import BlockerKind, BlockerState
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.kernel import Kernel
from src.observability.config import ObservabilityConfig, ObservabilityMode
from src.platform.rng import DeterministicRNG
from tests.integration.observability.test_decision_trace_determinism import SEED, _build_profile, _build_state
from tests.named_run_dirs import remove_run_dir
from tools.rpg_measure import goal_baseline_common as common

TICKS = 40
RUN_IDS = ("test_goal_baseline_recording_off", "test_goal_baseline_recording_on")


@pytest.fixture(autouse=True)
def _clean():
    ObservabilityConfig.clear_all_overrides()
    ObservabilityConfig.set_override_mode(ObservabilityMode.LIGHT)
    for run_id in RUN_IDS:
        remove_run_dir(run_id)
    yield
    ObservabilityConfig.clear_all_overrides()
    for run_id in RUN_IDS:
        remove_run_dir(run_id)


def _blocked_state():
    """The scenario's hero with an access blocker, so ``resolve_blocker`` has something to win with."""
    state = _build_state()
    hero = state.entities[1]
    blocker = BlockerState(id="blocker_access", kind=BlockerKind.ACCESS, subject="(8.0, 8.0)")
    hero = replace(hero, strategic=replace(hero.strategic, blockers={blocker.id: blocker}))
    return replace(state, entities={hero.id: hero})


def _hashes(run_id: str, trace: bool) -> list[str]:
    ObservabilityConfig.set_flag_override("OBS_GOAL_CHOICE_TRACE", trace)
    kernel = Kernel(
        profile=_build_profile(), state=_blocked_state(), rng=DeterministicRNG(SEED), run_id=run_id,
        flags={"no_frame_pacing": True, "audit_mode": True},
    )
    hashes = []
    try:
        for _ in range(TICKS):
            if trace:
                common.shared_tiles(kernel.state)
            kernel.tick_once()
            hashes.append(CanonicalStateHasher.get_hash(kernel.state))
    finally:
        kernel.shutdown()
    return hashes


def test_recording_leaves_the_state_hash_alone():
    plain = _hashes(RUN_IDS[0], trace=False)
    with common.counting_goal_passes() as counts, common.recording_blocker_wins() as wins:
        recorded = _hashes(RUN_IDS[1], trace=True)
    assert counts.by_body, "no goal pass was counted, so the comparison says nothing"
    assert wins and wins[0]["blocker_kind"] == "access" and wins[0]["subject"] == "(8.0, 8.0)"
    assert recorded == plain
