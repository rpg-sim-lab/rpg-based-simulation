"""The curiosity goal's ``ask`` option: whom a body asks, and when it asks no one."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals import curiosity_scorer
from src.ai.goals.curiosity_scorer import CuriosityScorer
from src.core.builder import V2EntityBuilder
from src.core.cognition import KnownPlace, Told
from src.core.fight import FightRecord
from src.core.state import AuthoritativeState, PersonalityComponent
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
    end_record,
)
from src.engine import known_places, news
from tests.helpers.clock import DAY_WORLD_TIME

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("unit")]

TICK = 5000
HERE = (50.0, 50.0)
CURIOUS, INCURIOUS = "profit_seeker", "disciplined_protector"


def _body(i=1, dx=0.0, *places, kind="human", profile=CURIOUS, projects=(), faction=None):
    properties = {"drive_profile_id": profile, **({"faction_id": faction} if faction else {})}
    body = V2EntityBuilder(i).kind(kind).location(HERE[0] + dx, HERE[1]).identity(properties=properties, personality=PersonalityComponent(bravery=0.0)).build()
    if places:
        body = known_places.with_known_places(body, places, 8)
    return replace(body, strategic=replace(body.strategic, projects={p.id: p for p in projects}))


def _bid(asker, *others):
    return CuriosityScorer().score(asker, AuthoritativeState(tick=TICK, seed=1, world_time=DAY_WORLD_TIME, entities={b.id: b for b in (asker, *others)}))


def _asked(body_id, ended_by):
    target = f"body:{body_id}"
    objective = ObjectiveState(id=f"curiosity_{target}", kind=ObjectiveKind.REACH_LOCATION, target=target, target_position=HERE, status=ObjectiveStatus.ACTIVE, errand_act="ask")
    return end_record(ProjectState(id="proj_curiosity_1", kind=GoalKind.CURIOSITY, objectives=[objective], active_objective_id=objective.id), ProjectStatus.ABANDONED, ended_by, TICK - 1)


def test_it_asks_the_nearest_body_in_sight_and_the_id_breaks_a_tie():
    bid = _bid(_body(), _body(3, 2.0), _body(2, -2.0), _body(4, 4.0))
    assert (bid.errand_act, bid.target_id, bid.target_pos) == ("ask", "body:2", (48.0, 50.0))
    assert bid.errand_search is not None and bid.errand_search.until_tick == TICK + 200


def test_scoring_does_not_read_the_others_memory(monkeypatch):
    monkeypatch.setattr(news, "tell_candidate", lambda *a: pytest.fail("the bid read the other's places"))
    assert _bid(_body(), _body(2, 2.0, KnownPlace("building:7", "inn", (80.0, 50.0), 5))) == _bid(_body(), _body(2, 2.0))


def test_a_body_without_curiosity_or_with_no_one_in_sight_does_not_ask():
    assert _bid(_body(profile=INCURIOUS), _body(2, 2.0)).errand_act != "ask"
    assert _bid(_body(), _body(2, 40.0)).errand_act != "ask"


@pytest.mark.parametrize("other", [
    _body(2, 2.0, kind="wolf"),                                                                       # no shared language
    replace(_body(2, 2.0), task=replace(_body(2).task, work_kind="ENTITY_ACT", payload={"action": "SLEEP"})),
    replace(_body(2, 2.0), navigation=replace(_body(2, 2.0).navigation, lodged_in=5)),
    replace(_body(2, 2.0), combat=replace(_body(2).combat, fight_record=FightRecord((), TICK, TICK, 1, None))),
])
def test_a_body_that_cannot_be_asked_is_not(other):
    assert _bid(_body(), other).errand_act != "ask"


def test_no_hostile_body_is_asked_however_many_are_in_sight():
    asker = _body(faction="town_council")
    assert _bid(asker, *(_body(i, i - 1.0, faction="town_council") for i in range(2, 8))).errand_act == "ask"
    assert _bid(asker, *(_body(i, i - 1.0, faction="bandit_company") for i in range(2, 8))).errand_act != "ask"


@pytest.mark.parametrize("ended_by, next_body_asked", [(ProjectEnd.REFUSED, False), (ProjectEnd.ARRIVED, True)])
def test_an_ask_that_ended_rests_the_body_and_after_a_refusal_every_body(ended_by, next_body_asked):
    asker = _body(projects=[_asked(2, ended_by)])
    assert _bid(asker, _body(2, 2.0)).errand_act != "ask"
    assert (_bid(asker, _body(3, 3.0)).errand_act == "ask") is next_body_asked


def test_a_told_place_in_reach_wins_over_asking():
    told = KnownPlace("building:7", "inn", (70.0, 50.0), TICK, told=Told(2, TICK))
    bid = _bid(_body(1, 0.0, told), _body(2, 2.0))
    assert (bid.errand_act, bid.target_id) == ("look", "building:7")


def test_no_body_is_asked_whose_way_is_refused(monkeypatch):
    monkeypatch.setattr(curiosity_scorer, "propose_target", lambda entity, position, tick, purpose: None if position == (52.0, 50.0) else position)
    assert _bid(_body(), _body(2, 2.0), _body(3, 3.0)).target_id == "body:3"


def test_a_held_ask_with_no_brief_raises():
    objective = ObjectiveState(id="curiosity_body:2", kind=ObjectiveKind.REACH_LOCATION, target="body:2", target_position=HERE, status=ObjectiveStatus.ACTIVE, errand_act="ask")
    held = ProjectState(id="proj_curiosity_1", kind=GoalKind.CURIOSITY, objectives=[objective], active_objective_id=objective.id)
    with pytest.raises(ValueError, match="needs a target, a brief"):
        _bid(_body(projects=[held]), _body(2, 2.0))
