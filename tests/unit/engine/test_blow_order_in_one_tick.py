"""Among the blows of one tick the body with more left over goes first; every other act keeps its place in id order."""
from __future__ import annotations

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import AuthoritativeState
from src.core.updates import EntityUpdate, StateUpdate, TaskUpdate
from src.engine.pipeline_phases.actions import ActionRoutingPhase, blows_by_readiness
from tests.helpers.swing import one_tick_swings

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]


def _body(entity_id: int, readiness: float, faction=Faction.HERO_GUILD, pos=(0.0, 0.0), hp=100):
    return (V2EntityBuilder(entity_id).kind("actor").location(*pos).identity(faction=faction)
            .combat(hp=hp, max_hp=100, atk=50, def_stat=0, attack_range=1, readiness=readiness).build())


def _act(entity_id: int, action: str, **payload):
    return entity_id, EntityUpdate(entity_id=entity_id, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": action, **payload}))


def _ids(actors):
    return [entity_id for entity_id, _ in actors]


@pytest.mark.parametrize("action", ["ATTACK", "SKILL", "AOE_ATTACK"])
def test_the_blow_with_more_left_over_goes_first(action):
    bodies = {1: _body(1, 100.0), 2: _body(2, 104.0)}

    assert _ids(blows_by_readiness([_act(1, action), _act(2, action)], bodies, 100.0)) == [2, 1]


def test_blows_with_nothing_left_over_are_parted_by_the_draw_not_by_the_bar():
    actors = [_act(1, "ATTACK"), _act(2, "ATTACK")]
    orders = {tick: _ids(blows_by_readiness(actors, {1: _body(1, 40.0), 2: _body(2, 100.0)}, 100.0, tick)) for tick in range(20)}

    assert orders == {tick: _ids(blows_by_readiness(actors, {1: _body(1, 100.0), 2: _body(2, 40.0)}, 100.0, tick)) for tick in range(20)}
    assert [1, 2] in orders.values() and [2, 1] in orders.values()


@pytest.mark.parametrize("action", ["EAT", "REST", "SELL", "WORK"])
def test_a_quick_body_does_not_get_the_last_bed_or_meal(action):
    bodies = {1: _body(1, 100.0), 2: _body(2, 108.0), 3: _body(3, 100.0), 4: _body(4, 105.0)}
    actors = [_act(1, action), _act(2, action), _act(3, "ATTACK"), _act(4, "ATTACK")]

    assert _ids(blows_by_readiness(actors, bodies, 100.0)) == [1, 2, 4, 3]


def test_the_fuller_bar_lands_the_killing_blow_although_its_id_is_higher():
    target = _body(1, 0.0, faction=Faction.MONSTER_HORDE, pos=(1.0, 0.0), hp=1)
    state = AuthoritativeState(tick=1, seed=42, entities={1: target, 2: _body(2, 100.0), 3: _body(3, 104.0, pos=(2.0, 0.0))})
    update = StateUpdate(entity_updates=dict([_act(2, "ATTACK", target_id=1), _act(3, "ATTACK", target_id=1)]))

    with one_tick_swings():
        routed = ActionRoutingPhase.route(state, update)

    assert routed.entity_updates[3].readiness_delta < 0.0
    assert [event.actor_id for event in routed.rejection_events] == [2]
