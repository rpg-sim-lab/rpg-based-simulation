"""Real kernel, default flags: a body walking to a node weighs its goals like any other body.

TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS. A goblin on its way to its second node sees prey that does nothing, and
takes up the hunt within one strategic cadence. Control: the same walk with no deer goes on to the end of the harvest. A human hurt on the same
walk breaks off to recover. The second node is a long walk away and the body knows of it: a body at work looks for no fight, so it must still be walking."""
from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.cognition import KnownPlace
from src.core.enums import Faction
from src.core.state import AuthoritativeState, ResourceNodeState
from src.core.strategic import GoalKind
from src.engine.kernel import Kernel
from src.engine.known_places import node_sign, with_known_places
from src.engine.policy import GovernorPolicy, RuntimeMode
from src.platform.rng import DeterministicRNG
from tests.helpers.clock import DAY_WORLD_TIME

SEED = 42
LONG_GATHER = 40  # the second node takes several strategic cadences
SETTLED = 12  # ticks into the second walk: past the new project's lock
FAR = 31.0  # the second node: 20 tiles from the first, so the walk outlasts SETTLED and one strategic cadence


def _node(node_id, x, required_ticks=2):
    return ResourceNodeState(id=node_id, kind="stone_outcrop", position=(x, 10.0), yields_item="stone", remaining_charges=1,
                             max_charges=1, required_ticks=required_ticks, respawn_cooldown=10_000)


def _on_its_second_walk(kind, faction):
    body = (V2EntityBuilder(1).kind(kind).location(10.0, 10.0).combat(hp=100, max_hp=100).identity(faction=faction)
            .lifecycle(active=True).build())
    far = _node(102, FAR, LONG_GATHER)
    body = with_known_places(body, [KnownPlace("node:102", far.kind, far.position, 1, node_sign(far, perception_settings()))], 8)
    state = AuthoritativeState(entities={1: body}, tick=1, seed=SEED, world_time=DAY_WORLD_TIME, town_center=(2.0, 10.0),
                               resource_nodes={101: _node(101, 11.0), 102: far})
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True})
    for _ in range(80):
        kernel.tick_once()
        project = _project(kernel)
        if project is not None and kernel._state.entities[1].navigation.target and str(project.active_objective_id).endswith("102"):
            return kernel
    kernel.shutdown()
    pytest.fail("the second walk never started")


def _project(kernel):
    body = kernel._state.entities[1]
    return body.strategic.projects.get(body.strategic.current_project_id or "")


def _walks(kernel):
    """On its way: it has a target and no action runs."""
    body = kernel._state.entities[1]
    return body.navigation.target is not None and body.action is None


def _stone(kernel):
    return sum(item.quantity for item in kernel._state.entities[1].inventory.items if item.item_id == "stone")


@pytest.mark.parametrize("offset", [(0.0, 2.0), (3.0, 2.0)])
@pytest.mark.parametrize("prey_in_sight", [True, False])
def test_a_goblin_on_its_way_to_a_node_takes_up_a_hunt_it_sees(offset, prey_in_sight):
    kernel = _on_its_second_walk("goblin", Faction.MONSTER_HORDE)
    try:
        for _ in range(SETTLED):
            kernel.tick_once()
        assert _project(kernel).kind == GoalKind.HARVESTING and _walks(kernel)
        x, y = kernel._state.entities[1].navigation.position
        deer = (V2EntityBuilder(2).kind("deer").location(x + offset[0], y + offset[1]).combat(hp=15, max_hp=15, atk=1)
                .identity(faction=Faction.HERO_GUILD).lifecycle(active=True).build())
        cadence = GovernorPolicy.from_mode(RuntimeMode.NORMAL).system_cadence.strategic_intelligence
        kinds = set()
        for _ in range(cadence):
            if prey_in_sight:  # the deer stands still and does nothing
                object.__setattr__(kernel._state, "entities", {1: kernel._state.entities[1], 2: deer})
            kernel.tick_once()
            kinds.add(getattr(_project(kernel), "kind", None))
        assert (GoalKind.COMBAT_ENGAGE in kinds) == prey_in_sight
        if not prey_in_sight:
            for _ in range(2 * LONG_GATHER):
                kernel.tick_once()
            assert _stone(kernel) == 2
    finally:
        kernel.shutdown()


def test_a_human_hurt_on_its_way_breaks_off_the_harvest_to_recover():
    """The second kind: recovery becomes the stronger goal on the way and is taken up before the node is empty."""
    kernel = _on_its_second_walk("human", Faction.HERO_GUILD)
    try:
        for _ in range(SETTLED):
            kernel.tick_once()
        assert _walks(kernel)
        body = kernel._state.entities[1]
        object.__setattr__(kernel._state, "entities", {1: replace(body, combat=replace(body.combat, hp=20))})
        cadence = GovernorPolicy.from_mode(RuntimeMode.NORMAL).system_cadence.strategic_intelligence
        for _ in range(cadence):
            kernel.tick_once()
            if _project(kernel).kind == GoalKind.RECOVER:
                break
        assert _project(kernel).kind == GoalKind.RECOVER
        assert _stone(kernel) == 1
    finally:
        kernel.shutdown()
