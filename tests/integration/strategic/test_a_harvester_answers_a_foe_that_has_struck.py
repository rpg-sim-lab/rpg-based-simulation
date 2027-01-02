"""Real kernel, default flags: a harvester walking to its second node answers a foe that HAS STRUCK as a body on another walk does.

TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS. The foe's hit wakes the body by its own route, so this says nothing about a
foe that is only seen: that is test_a_harvester_weighs_its_goals_on_its_way. Control: the same foe and stage, a body walking to the place an
access blocker names."""
from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.builder import V2EntityBuilder
from src.core.self_model import LearnedRating
from src.core.species import species_of
from src.core.state import AuthoritativeState, ResourceNodeState, TaskComponent
from src.core.strategic import BlockerState
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from tests.helpers.clock import DAY_WORLD_TIME

pytestmark = pytest.mark.usefixtures("blows_land_at_once")  # the question is the answer to a hit, not the time of a swing

SEED = 42
FOE_OF = {"human": "goblin", "goblin": "human"}


def _node(node_id, x):
    return ResourceNodeState(id=node_id, kind="stone_outcrop", position=(x, 10.0), yields_item="stone", remaining_charges=1,
                             max_charges=1, required_ticks=2, respawn_cooldown=10_000)


def _project(body):
    return body.strategic.projects.get(body.strategic.current_project_id or "")


def _staged_threat(kernel, kind):
    """A stronger foe two tiles south that has just struck the body and means to go on; the body is hurt and knows the danger."""
    body = kernel._state.entities[1]
    x, y = body.navigation.position
    foe = (V2EntityBuilder(2).kind(FOE_OF[kind]).location(x, y + 2).combat(hp=1000, max_hp=1000).lifecycle(active=True).build())
    foe = replace(foe, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": 1}))
    rating = LearnedRating("danger", species_of(foe), "hurt_by", kernel._state.tick, "extreme")
    body = replace(body, self_model=body.self_model.with_learned({rating.key: rating}),
                   combat=replace(body.combat, hp=20, last_attacker_id=2, last_hit_attackers=(2,), last_hit_tick=kernel._state.tick))
    object.__setattr__(kernel._state, "entities", {1: body, 2: foe})
    return foe.navigation.position


def _answer(kind, *, harvesting):
    """Ticks from the foe's arrival until the body turns its walk on the foe, and until it strikes."""
    builder = V2EntityBuilder(1).kind(kind).location(10.0, 10.0).combat(hp=100, max_hp=100).lifecycle(active=True)
    if not harvesting:
        builder = builder.strategic(blockers={"b1": BlockerState(id="b1", kind="access", subject="(30.0, 10.0)")})
    state = AuthoritativeState(entities={1: builder.build()}, tick=1, seed=SEED, world_time=DAY_WORLD_TIME,
                               resource_nodes={101: _node(101, 11.0), 102: _node(102, 13.0)} if harvesting else {})
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True})
    try:
        for _ in range(80):
            kernel.tick_once()
            body = kernel._state.entities[1]
            project = _project(body)
            if project is None or body.navigation.target is None:
                continue
            if harvesting and str(project.active_objective_id).endswith("102"):
                assert not body.strategic.blockers  # the second walk, with nothing held from the first harvest
                break
            if not harvesting and body.navigation.position[0] >= 13.0:
                break
        else:
            pytest.fail("the walk the scene needs never started")
        foe_at = _staged_threat(kernel, kind)
        turned = struck = None
        for tick in range(1, 9):
            kernel.tick_once()
            body = kernel._state.entities[1]
            if turned is None and body.navigation.target == foe_at:
                turned = tick
            if struck is None and (body.task.payload or {}).get("action") == "ATTACK":
                struck = tick
        return turned, struck
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("kind", ["human", "goblin"])
def test_a_harvester_on_its_second_walk_answers_a_foe_that_has_struck_as_another_walker_does(kind):
    control = _answer(kind, harvesting=False)
    assert None not in control
    harvester = _answer(kind, harvesting=True)
    assert None not in harvester
    assert all(mine <= theirs for mine, theirs in zip(harvester, control))
