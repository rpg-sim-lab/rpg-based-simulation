"""A blow starts a swing and lands at its end (TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING): what the start pays, what the landing does, and what a swinging body may not do."""
from __future__ import annotations

import dataclasses

import pytest

from src.content.actions import swing_length
from src.content.blow_settings import blow_settings, full_readiness
from src.core.busy import swinging
from src.core.updates import StateUpdate, TaskUpdate, EntityUpdate
from src.engine.action_wake import action_woken
from src.engine.blow_time import bar_rate, ticks_between_blows
from src.engine.domain.combat_actions import CombatActions
from src.engine.pipeline_phases.actions import ActionRoutingPhase
from src.engine.pipeline_phases.body_actions import BodyActionPhase
from src.engine.pipeline_phases.interactions import gathering_triggers_phase
from tests.helpers.entities import make_entity, make_state

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

ME, FOE = 1, 2
TICK = 7


def _me(**changes):
    return make_entity(ME, kind="human", pos=(0.0, 0.0), atk=20, attack_range=1, hp=100, max_hp=100,
                       properties={"faction_id": "town_council", "archetype_id": "adventurer_hero"}, **{"readiness": 100.0, **changes})


def _foe(pos=(1.0, 0.0)):
    return make_entity(FOE, kind="goblin", pos=pos, atk=5, def_stat=0, attack_range=1, hp=1000, max_hp=1000,
                       properties={"faction_id": "goblin_warband", "archetype_id": "goblin_raider"})


def _started(me, foe, tick=TICK):
    """The striker's update at the start of its blow."""
    state = make_state(entities=[me, foe], tick=tick, world_time=1200)
    updates = CombatActions.execute_attack(me, {"target_id": foe.id}, tick, None, state)
    assert set(updates) == {me.id}, "the start touches the striker only"
    return updates[me.id]


def _mid_swing(me, foe):
    return dataclasses.replace(me, action=_started(me, foe).action.set_record)


def _route(me, foe, tick):
    state = make_state(entities=[me, foe], tick=tick, world_time=1200)
    return state, ActionRoutingPhase.route(state, StateUpdate())


def test_the_start_pays_and_writes_the_record_of_half_an_interval() -> None:
    me = _me()
    staged = _started(me, _foe())
    length = swing_length("blow", int(ticks_between_blows(bar_rate(me))))
    record = staged.action.set_record
    assert (record.action, record.target.number, record.since_tick, record.until_tick) == ("blow", FOE, TICK, TICK + length - 1)
    assert staged.readiness_delta == -full_readiness()
    assert staged.stamina_update.current_delta == -blow_settings().blow_stamina_cost


def test_a_swing_lands_in_its_last_tick_when_nobody_else_acts_also_out_of_reach() -> None:
    me = _mid_swing(_me(), _foe())
    last = me.action.until_tick
    state, update = _route(me, _foe(pos=(9.0, 0.0)), last)
    assert gathering_triggers_phase("action_routing", state, StateUpdate())
    assert update.entity_updates[FOE].combat.damage_taken > 0
    assert update.entity_updates[ME].stamina_update is None, "the price was paid at the start"
    assert not _route(me, _foe(), last - 1)[1].entity_updates


@pytest.mark.parametrize("lost", ["dead_target", "dead_striker"])
def test_a_lost_blow_lands_nothing(lost: str) -> None:
    me, foe = _mid_swing(_me(), _foe()), _foe()
    body = foe if lost == "dead_target" else me
    body = dataclasses.replace(body, combat=dataclasses.replace(body.combat, alive=False, hp=0))
    me, foe = (me, body) if lost == "dead_target" else (body, foe)
    assert FOE not in _route(me, foe, me.action.until_tick)[1].entity_updates


def test_a_swinging_body_takes_no_other_action_is_not_woken_and_keeps_its_record() -> None:
    me = _mid_swing(_me(), _foe())
    state = make_state(entities=[me, _foe()], tick=TICK + 1, world_time=1200)
    eat = StateUpdate(entity_updates={ME: EntityUpdate(entity_id=ME, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "EAT"}))})
    assert ActionRoutingPhase.route(state, eat).entity_updates[ME].task.payload_set == {}
    assert swinging(me) and not action_woken(me, state, threat_every=1)
    carried_on = BodyActionPhase.run(state, eat).entity_updates.get(ME)
    assert carried_on is None or carried_on.action is None
    done = make_state(entities=[me, _foe()], tick=me.action.until_tick, world_time=1200)
    assert BodyActionPhase.run(done, StateUpdate()).entity_updates[ME].action.clear
