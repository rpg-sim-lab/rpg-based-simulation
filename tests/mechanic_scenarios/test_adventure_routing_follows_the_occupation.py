"""A body is routed to adventuring by its occupation, not by a role number, through the real kernel (item 6 stage R3c; item 8 point 2).

World: one compiled ``hero`` body of ``crowded_frontier`` (seed 42), alone, by day, needs zeroed and inventory empty. The classic compiler writes it no ``role_id`` and no cognition profile.
The control is the same body, role number unchanged, with the ``guard`` occupation. Setup only; nothing is forced per tick.
The routing is seen through the run's decision-trace writer slot, which the adventure scorer writes to for every body it routes. The recorder takes the slot after the kernel
has installed its own writer and only reads.
"""
from dataclasses import replace

import pytest

from src.observability.active_decision_trace import set_active_writer
from src.config.profiles import PROD_SMALL
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.scenario import compile_world, empty_inventories

WORLD_ID = "crowded_frontier"
SEED = 42
TICKS = 60
FLAGS = {"no_frame_pacing": True, "no_replay": True}


class _Routed:
    """Records which bodies the adventure scorer routed."""

    def __init__(self):
        self.entity_ids = set()

    def write_trace(self, entity_id, tick, scored_candidates):
        self.entity_ids.add(entity_id)


def _one_body(occupation):
    state = compile_world(WORLD_ID, SEED)
    body_id = min(i for i, e in state.entities.items() if e.identity.occupation == "hero" and e.combat.alive and e.navigation.lodged_in is None)
    body = state.entities[body_id]
    assert not {"role_id", "cognition_profile_id"} & set(body.identity.properties), "setup: the classic compiler writes neither"
    body = replace(body, identity=replace(body.identity, occupation=occupation), biological=replace(body.biological, hunger=0.0, sleep_debt=0.0, rest_pressure=0.0))
    return empty_inventories(replace(state, entities={body_id: body}, world_time=DAY_WORLD_TIME)), body_id


@pytest.mark.parametrize("occupation, routed", [("hero", True), ("guard", False)])
def test_the_same_body_is_routed_to_adventuring_only_with_an_adventuring_occupation(occupation, routed):
    state, body_id = _one_body(occupation)
    seen = _Routed()
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags=dict(FLAGS), executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    try:
        set_active_writer(seen)
        for _ in range(TICKS):
            kernel.tick_once()
        assert kernel._state.entities[body_id].combat.alive, "setup: the body lived through the run"
    finally:
        kernel.shutdown()  # clears the writer slot
    assert (body_id in seen.entity_ids) is routed
