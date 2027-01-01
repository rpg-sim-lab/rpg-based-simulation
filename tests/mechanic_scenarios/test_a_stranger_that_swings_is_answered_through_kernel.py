"""Through the real kernel, default flags: a body of no enemy kind has a swing under way at a body, and that body answers before the hit lands
(TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING).

A townsperson of the subject's own people, beside it or four tiles off with a bow's reach; the swing is staged as its open record. Control: the same stage with no swing,
where the subject leaves the townsperson alone."""
from dataclasses import replace

import pytest

from src.content.actions import swing_length
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.engine.blow_time import bar_rate, ticks_between_blows
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import scenario_kernel

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

SEED = 42
FLAGS = {"no_frame_pacing": True, "no_replay": True}
SUBJECT, STRANGER = 1, 2
BOW_REACH = 5


def _body(eid, x, archetype, reach):
    return make_entity(eid, kind="human", pos=(float(x), 0.0), hp=200, max_hp=200, atk=15, def_stat=4, readiness=100, attack_range=reach,
                       properties={"faction_id": "town_council", "archetype_id": archetype})


def _answers(distance, swings):
    """The ticks, before the stranger's hit could land, on which the subject's own swing or held decision names the stranger; and the tick the hit would land."""
    subject = _body(SUBJECT, 0, "adventurer_hero", 1)
    stranger = _body(STRANGER, distance, "village_worker", 1 if distance == 1 else BOW_REACH)
    until = swing_length("blow", int(ticks_between_blows(bar_rate(stranger))))
    if swings:
        stranger = replace(stranger, action=ActionRecord("blow", ActionTarget(TargetSort.BODY, SUBJECT), since_tick=1, until_tick=until))
    kernel = scenario_kernel(make_state(entities=[subject, stranger], tick=1, seed=SEED, world_time=1200), seed=SEED, flags=FLAGS)
    try:
        answered = []
        while kernel.state.tick < until:
            kernel.tick_once()
            body = kernel.state.entities[SUBJECT]
            held = body.task.held_intent
            own_swing = body.action is not None and body.action.target.sort is TargetSort.BODY and body.action.target.number == STRANGER
            if own_swing or (held is not None and held.subject is not None and STRANGER in held.subject.ids):
                answered.append(kernel.state.tick)
        return answered, until
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("distance", [1, 4], ids=["beside", "an archer four tiles off"])
def test_a_stranger_that_swings_is_answered_before_its_hit_lands(distance):
    answered, _ = _answers(distance, swings=True)
    assert answered, "nothing answered the swing before it landed"
    assert _answers(distance, swings=False)[0] == [], "control: a stranger that does not swing is left alone"
