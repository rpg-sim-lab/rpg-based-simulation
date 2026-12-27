"""Real kernel, default flags: harvesting a node successfully leaves the body with no blocker.

TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS. A blocker is a reason a goal cannot be achieved; a harvest step that
went through is none. Positive control: the body did gather."""
from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, ResourceNodeState
from src.core.strategic import BlockerState, ProjectEnd, ProjectStatus
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from tests.helpers.clock import DAY_WORLD_TIME

SEED = 42


@pytest.mark.parametrize("kind", ["human", "goblin"])
def test_a_successful_harvest_files_no_blocker(kind):
    body = V2EntityBuilder(1).kind(kind).location(10.0, 10.0).combat(hp=100, max_hp=100).lifecycle(active=True).build()
    node = ResourceNodeState(id=101, kind="stone_outcrop", position=(11.0, 10.0), yields_item="stone", remaining_charges=3,
                             max_charges=3, required_ticks=2, respawn_cooldown=10_000)
    state = AuthoritativeState(entities={1: body}, tick=1, seed=SEED, world_time=DAY_WORLD_TIME, resource_nodes={101: node})
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True})
    try:
        held = set()
        for _ in range(80):
            kernel.tick_once()
            held |= set(kernel._state.entities[1].strategic.blockers)
        assert [item.item_id for item in kernel._state.entities[1].inventory.items] == ["stone"]
        assert held == set()
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("kind", ["human", "wolf"])
@pytest.mark.parametrize("cleared", [True, False])
def test_a_resolve_blocker_project_ends_when_its_blocker_is_cleared(kind, cleared):
    """The body stands away from the place the blocker names, so only the clearing can end the project. Control: it is left standing."""
    body = (V2EntityBuilder(1).kind(kind).location(10.0, 10.0).combat(hp=100, max_hp=100).lifecycle(active=True)
            .strategic(blockers={"b1": BlockerState(id="b1", kind="access", subject="(40.0, 10.0)")}).build())
    state = AuthoritativeState(entities={1: body}, tick=1, seed=SEED, world_time=DAY_WORLD_TIME)
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True})

    def strategic():
        return kernel._state.entities[1].strategic

    try:
        for _ in range(40):
            kernel.tick_once()
            if strategic().current_project_id:
                break
        project_id = strategic().current_project_id
        assert strategic().projects[project_id].kind == "resolve_blocker"

        if cleared:
            entity = kernel._state.entities[1]
            done = replace(strategic().blockers["b1"], resolved=True)
            entity = replace(entity, strategic=replace(strategic(), blockers={"b1": done}))
            object.__setattr__(kernel._state, "entities", {1: entity})
        kernel.tick_once()

        project = strategic().projects[project_id]
        if cleared:
            assert (project.status, project.ended_by) == (ProjectStatus.COMPLETED, ProjectEnd.BLOCKER_CLEARED)
        else:
            assert project.status == ProjectStatus.ACTIVE
    finally:
        kernel.shutdown()
