"""The ``ask`` errand: each way it ends, and whom it rests."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.live_record_route import errand_record_closed
from src.content.errand_settings import errand_settings
from src.core.builder import V2EntityBuilder
from src.core.cognition import KnownPlace
from src.core.fight import FightRecord
from src.core.state import AuthoritativeState
from src.core.strategic import (
    ErrandSearch,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
    end_record,
)
from src.engine import known_places
from src.strategy.errand import resting
from tests.helpers.clock import DAY_WORLD_TIME

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("unit")]

TICK = 1000
ASKED = "body:2"


def _person(i, x, *places):
    body = V2EntityBuilder(i).kind("human").location(x, 10.0).build()
    return known_places.with_known_places(body, places, 8) if places else body


def _ask(until=TICK + 200):
    objective = ObjectiveState(id=f"curiosity_{ASKED}", kind=ObjectiveKind.REACH_LOCATION, target=ASKED, target_position=(11.0, 10.0), status=ObjectiveStatus.ACTIVE,
                               errand_act="ask", errand_search=ErrandSearch(("building",), (), until))
    return ProjectState(id="proj_curiosity_1", kind=GoalKind.CURIOSITY, objectives=[objective], active_objective_id=objective.id)


def _end(asker, teller, project=None, tick=TICK):
    project = project or _ask()
    ended = errand_record_closed(AuthoritativeState(tick=tick, seed=1, world_time=DAY_WORLD_TIME, entities={asker.id: asker, teller.id: teller}), asker, project)
    return None if ended is None else ended.ended_by


def _asleep(body):
    return replace(body, task=replace(body.task, work_kind="ENTITY_ACT", payload={"action": "SLEEP"}))


def _lodged(body):
    return replace(body, navigation=replace(body.navigation, lodged_in=5))


def _fighting(body):
    return replace(body, combat=replace(body.combat, fight_record=FightRecord((), TICK, TICK, 1, None)))


def _place():
    return KnownPlace("building:7", "inn", (30.0, 10.0), 5)


def test_a_learned_place_ends_it_arrived():
    assert _end(_person(1, 10.0, _place()), _person(2, 11.0)) == ProjectEnd.ARRIVED


def test_a_body_with_nothing_to_tell_refuses_and_one_with_something_is_waited_on():
    assert _end(_person(1, 10.0), _person(2, 11.0)) == ProjectEnd.REFUSED
    assert _end(_person(1, 10.0), _person(2, 11.0, _place())) is None


def test_from_beyond_talking_distance_there_is_no_end_yet():
    assert _end(_person(1, 10.0), _person(2, 15.0)) is None


@pytest.mark.parametrize("gone", [lambda b: replace(b, navigation=replace(b.navigation, position=(60.0, 10.0))), _asleep, _lodged, _fighting])
def test_a_body_that_cannot_be_asked_now_ends_it(gone):
    assert _end(_person(1, 10.0), gone(_person(2, 11.0, _place()))) == ProjectEnd.PLACE_GONE


def test_it_is_spent_at_its_tick():
    assert _end(_person(1, 10.0), _person(2, 15.0), _ask(until=TICK)) == ProjectEnd.TIME_SPENT


@pytest.mark.parametrize("ended_by, others_rest", [(ProjectEnd.REFUSED, True), (ProjectEnd.ARRIVED, False), (ProjectEnd.PLACE_GONE, False), (ProjectEnd.TIME_SPENT, False)])
def test_a_refusal_rests_every_ask_and_any_other_end_only_that_body(ended_by, others_rest):
    ended = end_record(_ask(), ProjectStatus.ABANDONED, ended_by, TICK)
    body = _person(1, 10.0)
    body = replace(body, strategic=replace(body.strategic, projects={ended.id: ended}))
    last = TICK + errand_settings().rest_ticks - 1
    assert resting(body, GoalKind.CURIOSITY, "ask", ASKED, last) and not resting(body, GoalKind.CURIOSITY, "ask", ASKED, last + 1)
    assert resting(body, GoalKind.CURIOSITY, "ask", "body:3", last) is others_rest
    assert not resting(body, GoalKind.CURIOSITY, "look", "building:7", last)


def test_an_ask_with_no_brief_raises():
    project = _ask()
    project = replace(project, objectives=[replace(project.objectives[0], errand_search=None)])
    with pytest.raises(ValueError, match="no brief"):
        _end(_person(1, 10.0), _person(2, 11.0), project)
