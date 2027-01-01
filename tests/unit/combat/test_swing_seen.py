"""A seen swing (TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING): an open blow on me is an act of the striker, and it wakes me once, on the tick after it starts,
when I perceive the striker."""
from __future__ import annotations

import dataclasses

import pytest

from src.content.interruption_settings import interruption_settings
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.engine import action_wake, interruption
from src.engine.observed_acts import swinging_at, swings_begun_last_tick
from src.engine.policy import GovernorPolicy
from src.engine.scheduler import DeterministicScheduler
from src.engine.tactical_threat import hostile_acts_on
from tests.helpers.entities import make_entity, make_state

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

ME, STRIKER, OTHER = 1, 2, 3
TICK = 7
SWING = ActionRecord("blow", ActionTarget(TargetSort.BODY, ME), since_tick=TICK - 1, until_tick=TICK + 4)
WORK = ActionRecord("harvest_heavy", ActionTarget(TargetSort.NODE, 101), since_tick=1, until_tick=600)


def _body(body_id, pos=(0.0, 0.0), *, record=None):
    body = make_entity(body_id, kind="human", pos=pos, hp=100, max_hp=100, readiness=100.0, properties={"faction_id": "town_council", "archetype_id": "adventurer_hero"})
    return dataclasses.replace(body, action=record)


def _striker(pos=(1.0, 0.0), *, record=SWING):
    return _body(STRIKER, pos, record=record)


def _with(body, part, **changes):
    return dataclasses.replace(body, **{part: dataclasses.replace(getattr(body, part), **changes)})


def _state(*bodies, tick=TICK):
    return make_state(entities=list(bodies), tick=tick, world_time=1200)


def _wakes(me, striker):
    state = _state(me, striker)
    return interruption.swing_seen_wakes(me, state, swings_begun_last_tick(state.entities, state.tick).get(ME, ()))


def test_an_open_swing_is_an_act_of_the_striker_on_its_target_only() -> None:
    me, striker = _body(ME), _striker()
    assert swinging_at(striker, me) and hostile_acts_on(striker, me, TICK), "a stranger of my own people: the swing alone is the act"
    assert not swinging_at(striker, _body(OTHER))
    for without in (_striker(record=None), _striker(record=WORK), _with(striker, "combat", alive=False, hp=0)):
        assert not swinging_at(without, me) and not hostile_acts_on(without, me, TICK)


def test_the_swings_of_the_last_tick_are_listed_by_target() -> None:
    bodies = {b.id: b for b in (_body(ME), _striker(), _body(OTHER, (0.0, 1.0), record=SWING))}
    assert swings_begun_last_tick(bodies, TICK) == {ME: (STRIKER, OTHER)}
    assert swings_begun_last_tick(bodies, TICK - 1) == {} and swings_begun_last_tick(bodies, TICK + 1) == {}, "once per swing"


def test_the_target_that_perceives_its_striker_is_woken() -> None:
    assert _wakes(_body(ME), _striker())


def _holding_strike_on(body_id):
    return _with(_body(ME), "task", held_intent=HeldIntent(HeldAction.STRIKE, IntentSubject(SubjectKind.BODY, (body_id,)), 1))


@pytest.mark.parametrize("me, striker", [
    (_with(_body(ME), "task", work_kind="ENTITY_ACT", payload={"action": "SLEEP"}), _striker()),
    (_with(_body(ME), "combat", alive=False, hp=0), _striker()),
    (_with(_body(ME), "biological", sleep_debt=10_000.0), _striker()),
    (_body(ME, record=ActionRecord("blow", ActionTarget(TargetSort.BODY, STRIKER), since_tick=1, until_tick=20)), _striker()),
    (_holding_strike_on(STRIKER), _striker()),
    (_body(ME), _striker((80.0, 0.0))),
], ids=["asleep", "dead", "collapsed", "in its own swing", "already striking it", "does not perceive it"])
def test_a_body_not_woken_by_a_swing_at_it(me, striker) -> None:
    assert not _wakes(me, striker)


def test_a_strike_held_on_another_body_does_not_hide_the_swing() -> None:
    assert _wakes(_holding_strike_on(OTHER), _striker())


def _turns(me, tick=TICK):
    items, _ = DeterministicScheduler().select_work(_state(me, _striker(), tick=tick), GovernorPolicy())
    return [i.work_kind for i in items if i.owner_id == ME]


def test_the_scheduler_gives_a_busy_target_a_turn_on_the_tick_after_the_swing_starts_only() -> None:
    assert _turns(_body(ME, record=WORK)) == ["ENTITY_BRAIN"]
    assert _turns(_body(ME, record=WORK), tick=TICK + 1) == []


def test_switched_off_in_data_a_busy_body_goes_on_and_a_free_one_is_still_woken(monkeypatch) -> None:
    settings = interruption_settings()
    off = settings.model_copy(update={"busy_wakes": {**settings.busy_wakes, "swing_seen": False}})
    monkeypatch.setattr(action_wake, "interruption_settings", lambda: off)
    assert _turns(_body(ME, record=WORK)) == ["ENTITY_BRAIN"], "the swing is also a present threat, which its own line wakes for"
    off = off.model_copy(update={"busy_wakes": {**off.busy_wakes, "threat": False}})
    assert _turns(_body(ME, record=WORK)) == []
    walking = _with(_body(ME), "task", work_kind="ENTITY_MOVE", payload={"target_position": (9.0, 0.0)})
    assert _turns(walking) == ["ENTITY_BRAIN"]
